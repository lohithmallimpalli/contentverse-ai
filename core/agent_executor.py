"""Autonomous LangGraph tool-calling agent executor for AgentPilot AI."""

from __future__ import annotations

import re
import time
import uuid
from typing import Annotated, Any, Callable, Sequence, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from config.settings import Settings, get_settings, redact_secrets
from core.llm import LLMConfigurationError, classify_gemini_error, create_gemini_llm
from core.prompts import build_system_prompt
from core.schemas import AgentExecutionResult, ExecutionStatus, ToolStatus, ToolTraceEvent
from tools.calculator import create_calculator_tool
from tools.web_search import SearchBackendFn, create_web_search_tool
from tracing.logger import TraceLogger

ProgressCallback = Callable[[dict[str, Any]], None]

_URL_PATTERN = re.compile(r"https?://[^\s\)\]>\"']+")
_RESULT_BLOCK_PATTERN = re.compile(
    r"\[\d+\]\s*Title:\s*(?P<title>.+?)\n\s*URL:\s*(?P<url>https?://\S+)",
    re.MULTILINE,
)


class AgentState(TypedDict):
    """State carried across steps of the LangGraph agent workflow."""

    messages: Annotated[list[BaseMessage], add_messages]
    iterations: int


def _extract_text_content(content: Any) -> str:
    """Normalize LangChain message content (string or multimodal list) into plain text."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(part for part in parts if part).strip()
    return str(content).strip()


def _build_selection_reason(tool_name: str, tool_args: dict[str, Any] | str) -> str:
    """Generate a concise observable explanation of why a tool was selected.

    Does not expose hidden chain-of-thought.
    """
    if tool_name == "web_search":
        query = tool_args.get("query", "") if isinstance(tool_args, dict) else str(tool_args)
        snippet = str(query).strip()[:90]
        return f"Retrieve current external information and source URLs for query: '{snippet}'."
    if tool_name == "calculator":
        expr = tool_args.get("expression", "") if isinstance(tool_args, dict) else str(tool_args)
        snippet = str(expr).strip()[:90]
        return f"Compute exact mathematical result using the safe AST calculator: '{snippet}'."
    return f"Invoke '{tool_name}' tool to gather required information for the task."


def _extract_sources_from_output(tool_name: str, output_text: str) -> list[dict[str, str]]:
    """Extract structured title/url source references from web_search tool outputs."""
    if tool_name != "web_search" or not output_text:
        return []

    sources: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    for match in _RESULT_BLOCK_PATTERN.finditer(output_text):
        title = match.group("title").strip()
        url = match.group("url").strip().rstrip(".,;")
        if url and url not in seen_urls:
            seen_urls.add(url)
            sources.append({"title": title, "url": url})

    if not sources:
        for url in _URL_PATTERN.findall(output_text):
            cleaned = url.rstrip(".,;")
            if cleaned not in seen_urls:
                seen_urls.add(cleaned)
                sources.append({"title": cleaned, "url": cleaned})

    return sources


def _detect_tool_error(output_text: str) -> tuple[bool, str | None]:
    """Check whether a formatted tool output represents a handled tool error."""
    lowered = output_text.strip().lower()
    error_prefixes = (
        "search error",
        "calculation error",
        "search backend error",
        "tool execution error",
    )
    if any(lowered.startswith(prefix) for prefix in error_prefixes):
        return True, output_text.strip()
    return False, None


class AgentPilotExecutor:
    """Autonomous multi-step LangGraph research agent with real-time events & tracing."""

    def __init__(
        self,
        *,
        llm: Any | None = None,
        tools: Sequence[BaseTool] | None = None,
        settings: Settings | None = None,
        trace_logger: TraceLogger | None = None,
        search_backend: SearchBackendFn | None = None,
        system_prompt: str | None = None,
        max_iterations: int | None = None,
        mode: str = "live",
        model_name: str | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.max_iterations = max(
            2, min(12, max_iterations if max_iterations is not None else self.settings.agent_max_iterations)
        )
        self.mode = mode
        self.model_name = model_name or self.settings.gemini_model
        self.system_prompt = system_prompt or build_system_prompt()
        self.trace_logger = trace_logger or TraceLogger(self.settings.trace_log_path)

        if tools is not None:
            self.tools = list(tools)
        else:
            self.tools = [
                create_web_search_tool(settings=self.settings, backend=search_backend),
                create_calculator_tool(),
            ]
        self.tools_by_name = {tool.name: tool for tool in self.tools}

        self._provided_llm = llm
        self._bound_llm: Any | None = None
        self._graph: Any | None = None

    def _build_graph(
        self,
        *,
        tool_timings: dict[str, float],
        on_event: ProgressCallback | None = None,
    ) -> Any:
        llm = self._provided_llm if self._provided_llm is not None else create_gemini_llm(self.settings)
        bound_llm = llm.bind_tools(self.tools)

        def emit(payload: dict[str, Any]) -> None:
            if on_event is not None:
                try:
                    on_event(payload)
                except Exception:
                    pass

        def call_model(state: AgentState) -> dict[str, Any]:
            step_iter = state.get("iterations", 0) + 1
            emit(
                {
                    "phase": "agent_thinking",
                    "iteration": step_iter,
                    "label": (
                        "Analyzing task and selecting tools..."
                        if step_iter == 1
                        else f"Analyzing tool outputs (iteration {step_iter})..."
                    ),
                }
            )
            response = bound_llm.invoke(state["messages"])
            calls = getattr(response, "tool_calls", None) or []
            if calls:
                names = ", ".join(str(c.get("name", "unknown")) for c in calls)
                emit(
                    {
                        "phase": "tool_selected",
                        "iteration": step_iter,
                        "tools": [str(c.get("name", "unknown")) for c in calls],
                        "label": f"Selected tool(s): {names}",
                    }
                )
            else:
                emit(
                    {
                        "phase": "synthesizing",
                        "iteration": step_iter,
                        "label": "Generating structured final report...",
                    }
                )
            return {
                "messages": [response],
                "iterations": step_iter,
            }

        def should_continue(state: AgentState) -> str:
            last_msg = state["messages"][-1]
            tool_calls = getattr(last_msg, "tool_calls", None) or []
            if not tool_calls:
                return END
            if state.get("iterations", 0) >= self.max_iterations:
                return END
            return "tools"

        def execute_tools(state: AgentState) -> dict[str, Any]:
            last_msg = state["messages"][-1]
            tool_calls = getattr(last_msg, "tool_calls", None) or []
            tool_messages: list[ToolMessage] = []

            for tc in tool_calls:
                tool_name = str(tc.get("name", ""))
                tool_args = tc.get("args") or {}
                call_id = str(tc.get("id") or f"call_{uuid.uuid4().hex[:8]}")

                if tool_name == "web_search":
                    q = str(tool_args.get("query", "")).strip()
                    start_label = f"Searching web: \"{q[:64]}\""
                elif tool_name == "calculator":
                    expr = str(tool_args.get("expression", "")).strip()
                    start_label = f"Calculating: {expr[:64]}"
                else:
                    start_label = f"Executing tool: {tool_name}"

                emit(
                    {
                        "phase": "tool_start",
                        "tool_name": tool_name,
                        "tool_input": tool_args,
                        "label": start_label,
                    }
                )

                t0 = time.perf_counter()
                tool = self.tools_by_name.get(tool_name)
                if tool is None:
                    output_text = f"Tool execution error: unknown tool '{tool_name}'."
                else:
                    try:
                        raw_output = tool.invoke(tool_args)
                        output_text = str(raw_output)
                    except Exception as exc:
                        output_text = f"Tool execution error in '{tool_name}': {redact_secrets(str(exc))}"
                elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                tool_timings[call_id] = elapsed_ms

                is_err, _ = _detect_tool_error(output_text)
                emit(
                    {
                        "phase": "tool_end",
                        "tool_name": tool_name,
                        "status": "error" if is_err else "success",
                        "duration_ms": elapsed_ms,
                        "label": f"{tool_name} {'failed' if is_err else 'completed'} ({elapsed_ms:.0f} ms)",
                    }
                )

                tool_messages.append(
                    ToolMessage(
                        content=output_text,
                        name=tool_name,
                        tool_call_id=call_id,
                    )
                )
            return {"messages": tool_messages}

        builder = StateGraph(AgentState)
        builder.add_node("agent", call_model)
        builder.add_node("tools", execute_tools)
        builder.add_edge(START, "agent")
        builder.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
        builder.add_edge("tools", "agent")
        return builder.compile()

    def run(
        self,
        user_task: str,
        *,
        log_traces: bool = True,
        on_event: ProgressCallback | None = None,
    ) -> AgentExecutionResult:
        """Execute a natural-language task through the autonomous tool-calling agent."""
        execution_id = f"exec-{uuid.uuid4().hex[:12]}"
        start_time = time.perf_counter()
        cleaned_task = (user_task or "").strip()

        if on_event is not None:
            try:
                on_event({"phase": "start", "execution_id": execution_id, "label": "Understanding request..."})
            except Exception:
                pass

        if not cleaned_task:
            error_msg = "Task input cannot be empty. Please provide a research or calculation request."
            if log_traces:
                self.trace_logger.log_execution_lifecycle(
                    execution_id=execution_id,
                    user_task="",
                    agent_action="input_validation_failed",
                    summary_output=error_msg,
                    status=ToolStatus.ERROR,
                    step_number=1,
                    error_message=error_msg,
                    duration_ms=0.0,
                    mode=self.mode,
                )
            return AgentExecutionResult(
                execution_id=execution_id,
                user_task="",
                final_answer=error_msg,
                status=ExecutionStatus.ERROR,
                error_message=error_msg,
                mode=self.mode,
                model_name=self.model_name,
            )

        tool_timings: dict[str, float] = {}
        try:
            graph = self._build_graph(tool_timings=tool_timings, on_event=on_event)
        except LLMConfigurationError as exc:
            error_msg = str(exc)
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            if log_traces:
                self.trace_logger.log_execution_lifecycle(
                    execution_id=execution_id,
                    user_task=cleaned_task,
                    agent_action="configuration_error",
                    summary_output=error_msg,
                    status=ToolStatus.ERROR,
                    step_number=1,
                    error_message=error_msg,
                    duration_ms=duration_ms,
                    mode=self.mode,
                )
            return AgentExecutionResult(
                execution_id=execution_id,
                user_task=cleaned_task,
                final_answer=f"Configuration Error: {error_msg}",
                status=ExecutionStatus.ERROR,
                duration_ms=duration_ms,
                error_message=error_msg,
                mode=self.mode,
                model_name=self.model_name,
            )

        initial_state: AgentState = {
            "messages": [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=cleaned_task),
            ],
            "iterations": 0,
        }

        trace_events: list[ToolTraceEvent] = []
        sources: list[dict[str, str]] = []
        seen_source_urls: set[str] = set()
        action_summaries: list[str] = []
        step_number = 0
        iterations = 0
        final_answer = ""
        pending_calls: dict[str, dict[str, Any]] = {}
        error_message: str | None = None
        hit_max_iterations = False

        try:
            final_state = graph.invoke(
                initial_state,
                config={"recursion_limit": self.max_iterations * 3 + 5},
            )
            messages: list[BaseMessage] = final_state.get("messages", [])
            iterations = int(final_state.get("iterations", 0))

            for msg in messages:
                if isinstance(msg, AIMessage):
                    calls = getattr(msg, "tool_calls", None) or []
                    if calls:
                        names = ", ".join(str(c.get("name", "unknown")) for c in calls)
                        action_summaries.append(f"Selected tool(s): {names}")
                        for call in calls:
                            call_id = str(call.get("id") or "")
                            if call_id:
                                pending_calls[call_id] = call
                            else:
                                pending_calls[f"__anon_{len(pending_calls)}"] = call
                    else:
                        text = _extract_text_content(msg.content)
                        if text:
                            final_answer = text
                            action_summaries.append("Synthesized final structured response.")

                elif isinstance(msg, ToolMessage):
                    step_number += 1
                    tool_name = str(getattr(msg, "name", "") or "unknown")
                    output_text = redact_secrets(_extract_text_content(msg.content))
                    call_id = str(getattr(msg, "tool_call_id", "") or "")
                    call_meta = pending_calls.get(call_id, {})
                    tool_input = call_meta.get("args", {})
                    tool_ms = tool_timings.get(call_id)

                    is_err, err_text = _detect_tool_error(output_text)
                    status = ToolStatus.ERROR if is_err else ToolStatus.SUCCESS
                    reason = _build_selection_reason(tool_name, tool_input)

                    event = ToolTraceEvent(
                        execution_id=execution_id,
                        step_number=step_number,
                        user_task=cleaned_task,
                        agent_action=f"Executed tool '{tool_name}'",
                        tool_name=tool_name,
                        tool_input=tool_input,
                        tool_output=output_text,
                        selection_reason=reason,
                        status=status,
                        error_message=err_text,
                        duration_ms=tool_ms,
                        mode=self.mode,
                    )
                    trace_events.append(event)
                    if log_traces:
                        self.trace_logger.log_event(event)

                    for src in _extract_sources_from_output(tool_name, output_text):
                        if src["url"] not in seen_source_urls:
                            seen_source_urls.add(src["url"])
                            sources.append(src)

            last_msg = messages[-1] if messages else None
            if (
                iterations >= self.max_iterations
                and isinstance(last_msg, AIMessage)
                and bool(getattr(last_msg, "tool_calls", None))
            ):
                hit_max_iterations = True
                error_message = (
                    f"Reached maximum iteration limit ({self.max_iterations}) before finishing."
                )
                if not final_answer:
                    final_answer = (
                        f"Execution stopped after reaching the maximum iteration limit "
                        f"({self.max_iterations}). Review the execution trace for collected tool outputs."
                    )

            if not final_answer and not hit_max_iterations:
                final_answer = (
                    "The agent completed tool execution but did not produce a final summary. "
                    "Please inspect the execution trace or retry with a more specific request."
                )

            any_tool_errors = any(ev.status == ToolStatus.ERROR for ev in trace_events)
            if hit_max_iterations:
                exec_status = ExecutionStatus.MAX_ITERATIONS
            elif any_tool_errors and final_answer:
                exec_status = ExecutionStatus.PARTIAL
            else:
                exec_status = ExecutionStatus.SUCCESS

        except Exception as exc:
            error_message = classify_gemini_error(exc, model_name=self.model_name)
            exec_status = ExecutionStatus.ERROR
            if not final_answer:
                final_answer = error_message

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        tools_used = list(dict.fromkeys(ev.tool_name for ev in trace_events))

        if log_traces:
            lifecycle_action = {
                ExecutionStatus.SUCCESS: "final_response",
                ExecutionStatus.PARTIAL: "execution_partial",
                ExecutionStatus.MAX_ITERATIONS: "max_iterations_reached",
                ExecutionStatus.ERROR: "execution_error",
                ExecutionStatus.TIMEOUT: "execution_timeout",
            }[exec_status]
            lifecycle_status = (
                ToolStatus.SUCCESS
                if exec_status in {ExecutionStatus.SUCCESS, ExecutionStatus.PARTIAL}
                else ToolStatus.ERROR
            )
            self.trace_logger.log_execution_lifecycle(
                execution_id=execution_id,
                user_task=cleaned_task,
                agent_action=lifecycle_action,
                summary_output=(final_answer[:300] + "...") if len(final_answer) > 300 else final_answer,
                status=lifecycle_status,
                step_number=step_number + 1,
                error_message=error_message,
                duration_ms=duration_ms,
                mode=self.mode,
            )

        if on_event is not None:
            try:
                on_event(
                    {
                        "phase": "complete",
                        "status": exec_status.value,
                        "duration_ms": duration_ms,
                        "label": f"Execution finished ({exec_status.value.upper()}) in {duration_ms:.0f} ms",
                    }
                )
            except Exception:
                pass

        return AgentExecutionResult(
            execution_id=execution_id,
            user_task=cleaned_task,
            final_answer=final_answer,
            status=exec_status,
            tool_calls=trace_events,
            tools_used=tools_used,
            sources=sources,
            iterations=iterations,
            duration_ms=duration_ms,
            error_message=error_message,
            mode=self.mode,
            model_name=self.model_name,
            action_summaries=action_summaries,
        )
