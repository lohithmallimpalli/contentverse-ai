"""CLI runner for executing AgentPilot AI evaluations."""

from __future__ import annotations

import argparse
import sys

from core.schemas import EvalMode
from evaluation.evaluator import run_evaluation


def main() -> int:
    """Parse CLI arguments and run the AgentPilot AI evaluation suite."""
    parser = argparse.ArgumentParser(
        description="Run AgentPilot AI evaluation benchmark (mock or live integration mode)."
    )
    parser.add_argument(
        "--mode",
        choices=["mock", "integration"],
        default="mock",
        help="Evaluation mode: 'mock' (offline deterministic) or 'integration' (real Gemini + web search).",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not persist JSON/Markdown reports to evaluation/results/.",
    )
    parser.add_argument(
        "--no-trace",
        action="store_true",
        help="Do not append evaluation executions to logs/agent_traces.jsonl.",
    )
    args = parser.parse_args()

    mode = EvalMode.MOCK if args.mode == "mock" else EvalMode.INTEGRATION
    try:
        summary = run_evaluation(
            mode=mode,
            save_results=not args.no_save,
            log_traces=not args.no_trace,
        )
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("=" * 68)
    print(f"AgentPilot AI Evaluation Summary ({summary.mode.value.upper()} MODE)")
    print("=" * 68)
    print(f"Run ID       : {summary.run_id}")
    print(f"Model        : {summary.model_name}")
    print(f"Total Tests  : {summary.total_tests}")
    print(f"Passed       : {summary.passed_tests}")
    print(f"Failed       : {summary.failed_tests}")
    print(f"Pass Rate    : {summary.pass_rate:.2f}%")
    if summary.json_path:
        print(f"JSON Report  : {summary.json_path}")
    if summary.markdown_path:
        print(f"MD Report    : {summary.markdown_path}")
    print("-" * 68)
    for res in summary.results:
        badge = "PASS" if res.passed else "FAIL"
        tools = ", ".join(res.actual_tools_used) if res.actual_tools_used else "none"
        print(f"[{badge}] {res.test_id} ({res.category}) | tools={tools} | calls={res.tool_call_count}")
        if res.failure_reasons:
            print(f"       -> {'; '.join(res.failure_reasons)}")
    print("=" * 68)
    return 0 if summary.failed_tests == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
