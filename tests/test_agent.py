"""Unit tests for the autonomous LangGraph agent executor and tracing."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage

from config.settings import Settings
from core.agent_executor import AgentPilotExecutor
from core.schemas import ExecutionStatus, SearchResultItem, WebSearchResponse
from tracing.logger import TraceLogger
from tracing.trace_reader import get_trace_metrics, group_executions, read_trace_events


class _LoopingLLM:
    """Fake LLM that keeps requesting calculator forever to verify max_iterations guard."""

    def bind_tools(self, tools: Any) -> "_LoopingLLM":
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        return AIMessage(
            content="",
            tool_calls=[{"name": "calculator", "args": {"expression": "1 + 1"}, "id": "loop1"}],
        )


class _MultiStepLLM:
    """Fake LLM executing web_search -> calculator -> structured final answer."""

    def __init__(self) -> None:
        self.turn = 0

    def bind_tools(self, tools: Any) -> "_MultiStepLLM":
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        self.turn += 1
        if self.turn == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {"name": "web_search", "args": {"query": "India population"}, "id": "c1"},
                    {"name": "web_search", "args": {"query": "China population"}, "id": "c2"},
                ],
            )
        if self.turn == 2:
            return AIMessage(
                content="",
                tool_calls=[
                    {"name": "calculator", "args": {"expression": "1428627663 - 1425671352"}, "id": "c3"},
                ],
            )
        return AIMessage(content="Population difference is 2,956,311.")


def _mock_search(query: str, max_results: int = 5) -> WebSearchResponse:
    return WebSearchResponse(
        query=query,
        provider="mock",
        ok=True,
        results=[
            SearchResultItem(
                title=f"Result for {query}",
                url=f"https://example.org/{query.replace(' ', '-')}",
                snippet="Verified test snippet.",
                source="mock",
            )
        ],
    )


def test_multistep_agent_and_jsonl_tracing(tmp_path: Path) -> None:
    log_path = tmp_path / "traces.jsonl"
    tracer = TraceLogger(log_path)
    executor = AgentPilotExecutor(
        llm=_MultiStepLLM(),
        trace_logger=tracer,
        search_backend=_mock_search,
        mode="mock",
        model_name="test-llm",
    )

    result = executor.run("Compare India and China populations.")
    assert result.status == ExecutionStatus.SUCCESS
    assert result.execution_id.startswith("exec-")
    assert result.tools_used == ["web_search", "calculator"]
    assert len(result.tool_calls) == 3
    assert len(result.sources) == 2
    assert "2,956,311" in result.final_answer

    events = read_trace_events(log_path)
    assert len(events) == 4  # 3 tool events + 1 lifecycle event
    grouped = group_executions(events)
    assert len(grouped) == 1
    assert grouped[0]["total_tool_calls"] == 3

    metrics = get_trace_metrics(log_path)
    assert metrics["total_executions"] == 1
    assert metrics["successful_executions"] == 1
    assert metrics["total_tool_calls"] == 3


def test_max_iteration_prevents_infinite_loop(tmp_path: Path) -> None:
    tracer = TraceLogger(tmp_path / "loop.jsonl")
    executor = AgentPilotExecutor(
        llm=_LoopingLLM(),
        trace_logger=tracer,
        max_iterations=3,
        mode="mock",
    )
    result = executor.run("Run forever.")
    assert result.status == ExecutionStatus.MAX_ITERATIONS
    assert result.iterations == 3
    assert "maximum iteration limit" in result.final_answer.lower()


def test_missing_api_key_handled_gracefully(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cfg = Settings(gemini_api_key=None, trace_log_path=tmp_path / "missing.jsonl")
    executor = AgentPilotExecutor(settings=cfg, mode="live")
    result = executor.run("Search something.")
    assert result.status == ExecutionStatus.ERROR
    assert "GEMINI_API_KEY" in result.final_answer


def test_empty_user_task_rejected(tmp_path: Path) -> None:
    tracer = TraceLogger(tmp_path / "empty.jsonl")
    executor = AgentPilotExecutor(llm=_MultiStepLLM(), trace_logger=tracer, mode="mock")
    result = executor.run("   ")
    assert result.status == ExecutionStatus.ERROR
    assert "empty" in result.final_answer.lower()


def test_progress_callbacks_and_tool_durations_recorded(tmp_path: Path) -> None:
    tracer = TraceLogger(tmp_path / "cb.jsonl")
    events: list[dict[str, Any]] = []
    executor = AgentPilotExecutor(
        llm=_MultiStepLLM(),
        trace_logger=tracer,
        search_backend=_mock_search,
        mode="mock",
    )
    result = executor.run("Compare India and China.", on_event=events.append)
    assert result.status == ExecutionStatus.SUCCESS
    phases = [ev["phase"] for ev in events]
    assert "start" in phases
    assert "tool_start" in phases
    assert "tool_end" in phases
    assert "complete" in phases
    assert all(tc.duration_ms is not None and tc.duration_ms >= 0 for tc in result.tool_calls)


def test_classify_gemini_errors() -> None:
    from core.llm import classify_gemini_error

    err_404 = classify_gemini_error(RuntimeError("404 models/gemini-2.5-flash is no longer available"), "gemini-2.5-flash")
    assert "gemini-3.5-flash-lite" in err_404
    err_429 = classify_gemini_error(RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded"))
    assert "quota" in err_429.lower()
    err_401 = classify_gemini_error(RuntimeError("401 API_KEY_INVALID"))
    assert "GEMINI_API_KEY" in err_401
    err_net = classify_gemini_error(RuntimeError("Connection reset by network"))
    assert "network" in err_net.lower()
