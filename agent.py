"""High-level public entry point for running AgentPilot AI tasks."""

from __future__ import annotations

import argparse
import json
from typing import Any, Sequence

from langchain_core.tools import BaseTool

from config.settings import Settings, get_settings
from core.agent_executor import AgentPilotExecutor
from core.schemas import AgentExecutionResult
from tools.web_search import SearchBackendFn
from tracing.logger import TraceLogger


def create_agent(
    *,
    llm: Any | None = None,
    tools: Sequence[BaseTool] | None = None,
    settings: Settings | None = None,
    trace_logger: TraceLogger | None = None,
    search_backend: SearchBackendFn | None = None,
    max_iterations: int | None = None,
    mode: str = "live",
    model_name: str | None = None,
) -> AgentPilotExecutor:
    """Instantiate an AgentPilotExecutor with project defaults."""
    return AgentPilotExecutor(
        llm=llm,
        tools=tools,
        settings=settings,
        trace_logger=trace_logger,
        search_backend=search_backend,
        max_iterations=max_iterations,
        mode=mode,
        model_name=model_name,
    )


def run_agent(
    task: str,
    *,
    settings: Settings | None = None,
    log_traces: bool = True,
    on_event: Any | None = None,
) -> AgentExecutionResult:
    """Run a single natural-language research task using the live Gemini agent."""
    cfg = settings or get_settings(reload_env=True)
    executor = create_agent(settings=cfg, mode="live", model_name=cfg.gemini_model)
    return executor.run(task, log_traces=log_traces, on_event=on_event)


def main() -> None:
    """CLI interface for quick manual AgentPilot AI runs."""
    parser = argparse.ArgumentParser(description="Run AgentPilot AI on a research task.")
    parser.add_argument("task", help="Natural-language task for the autonomous agent.")
    parser.add_argument("--json", action="store_true", help="Output raw JSON result.")
    parser.add_argument("--no-trace", action="store_true", help="Disable JSONL trace logging.")
    args = parser.parse_args()

    result = run_agent(args.task, log_traces=not args.no_trace)
    if args.json:
        print(json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False))
        return

    print(f"Execution ID : {result.execution_id}")
    print(f"Status       : {result.status.value}")
    print(f"Tools Used   : {', '.join(result.tools_used) if result.tools_used else 'None'}")
    print(f"Tool Calls   : {len(result.tool_calls)}")
    print(f"Duration     : {result.duration_ms:.2f} ms")
    print("-" * 60)
    print(result.final_answer)


if __name__ == "__main__":
    main()
