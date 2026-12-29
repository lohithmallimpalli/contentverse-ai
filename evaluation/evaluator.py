"""AgentPilot AI Evaluation Framework (AI-7).

Supports two strictly separated modes:
1. MOCK mode: Deterministic scripted tool-calling LLM + deterministic search fixtures
   driving the REAL LangGraph executor, REAL calculator tool, REAL web_search wrapper,
   and REAL JSONL tracer. Used for CI/unit validation and controlled failure tests.
2. INTEGRATION mode: Live Google Gemini model + live web search + calculator tools.
   Requires GEMINI_API_KEY. Never mixes results with mock runs.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from config.settings import Settings, get_settings
from core.agent_executor import AgentPilotExecutor
from core.llm import check_gemini_readiness, create_gemini_llm
from core.schemas import (
    EvalCaseResult,
    EvalMode,
    EvalRunSummary,
    EvalTestCase,
    SearchResultItem,
    ToolStatus,
    WebSearchResponse,
)
from evaluation.metrics import (
    compute_category_breakdown,
    compute_pass_rate,
    evaluate_assertions,
    identify_failure_patterns,
)
from tools.web_search import SearchBackendFn
from tracing.logger import TraceLogger


def load_evaluation_dataset(dataset_path: Path | str | None = None) -> list[EvalTestCase]:
    """Load and validate evaluation test cases from dataset.json."""
    path = Path(dataset_path) if dataset_path is not None else get_settings().evaluation_dataset_path
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [EvalTestCase.model_validate(item) for item in raw]


def _make_mock_search_backend(case: EvalTestCase) -> SearchBackendFn:
    """Create a deterministic search backend for a specific evaluation case."""

    def _backend(query: str, max_results: int = 5) -> WebSearchResponse:
        if case.mock_simulate_search_failure:
            return WebSearchResponse(
                query=query,
                provider="mock-search",
                ok=False,
                error="Simulated network outage: search endpoint unreachable (HTTP 503).",
            )

        q_lower = query.lower()
        for key, entries in case.mock_search_map.items():
            if key.lower() in q_lower:
                items = [
                    SearchResultItem(
                        title=entry.get("title", ""),
                        url=entry.get("url", ""),
                        snippet=entry.get("snippet", ""),
                        source="mock-search",
                    )
                    for entry in entries[:max_results]
                ]
                return WebSearchResponse(
                    query=query,
                    provider="mock-search",
                    ok=True,
                    results=items,
                )

        # No matching fixture => simulate missing search info cleanly
        return WebSearchResponse(query=query, provider="mock-search", ok=True, results=[])

    return _backend


def _extract_calc_value(text: str) -> str:
    match = re.search(r"=\s*([-\d,\.eE+]+)", text or "")
    return match.group(1) if match else (text or "unavailable")


def _extract_sources_markdown(tool_messages: list[ToolMessage]) -> list[str]:
    sources: list[str] = []
    seen: set[str] = set()
    for tm in tool_messages:
        if getattr(tm, "name", "") != "web_search":
            continue
        text = str(tm.content)
        for match in re.finditer(r"\[\d+\]\s*Title:\s*(.+?)\n\s*URL:\s*(https?://\S+)", text):
            title = match.group(1).strip()
            url = match.group(2).strip()
            if url not in seen:
                seen.add(url)
                sources.append(f"- [{title}]({url})")
    return sources


class DeterministicEvalLLM:
    """Scripted tool-calling LLM used ONLY in deterministic mock evaluation mode.

    Implements the minimal `bind_tools` + `invoke` interface consumed by
    AgentPilotExecutor so the exact same LangGraph orchestration loop, tool
    validation, error handling, and JSONL tracing execute end-to-end.
    """

    def __init__(self, case: EvalTestCase) -> None:
        self.case = case
        self._turn = 0

    def bind_tools(self, tools: Any) -> "DeterministicEvalLLM":
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        self._turn += 1
        tool_messages = [m for m in messages if isinstance(m, ToolMessage)]
        scenario = self.case.scenario_type

        if scenario == "simple_search":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "Japan capital city Tokyo population"}, "id": "c1"}
                    ],
                )
            sources = _extract_sources_markdown(tool_messages)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    "The capital city of Japan is **Tokyo**, with an estimated metropolitan population of roughly **37 million**.\n\n"
                    "### Key Findings\n"
                    "- Tokyo serves as Japan's capital and largest metropolitan region.\n\n"
                    "### Sources\n" + ("\n".join(sources) if sources else "- None returned")
                )
            )

        if scenario == "multi_search":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "Python programming language founding year"}, "id": "c1"},
                        {"name": "web_search", "args": {"query": "Rust programming language founding year"}, "id": "c2"},
                    ],
                )
            sources = _extract_sources_markdown(tool_messages)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    "- **Python** was first released in **1991** by Guido van Rossum.\n"
                    "- **Rust** began in 2006, was announced in **2010**, and reached v1.0 in **2015**.\n\n"
                    "### Sources\n" + "\n".join(sources)
                )
            )

        if scenario == "india_china_diff":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "India population UN estimate"}, "id": "c1"},
                        {"name": "web_search", "args": {"query": "China population UN estimate"}, "id": "c2"},
                    ],
                )
            if self._turn == 2:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "calculator", "args": {"expression": "1428627663 - 1425671352"}, "id": "c3"}
                    ],
                )
            diff_val = _extract_calc_value(str(tool_messages[-1].content))
            sources = _extract_sources_markdown(tool_messages)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    f"Based on retrieved figures, the population **difference** between India and China is **{diff_val}**.\n\n"
                    "### Key Findings\n"
                    "- India: 1,428,627,663\n"
                    "- China: 1,425,671,352\n\n"
                    "### Calculations\n"
                    f"- `1428627663 - 1425671352` = **{diff_val}**\n\n"
                    "### Sources\n" + "\n".join(sources)
                )
            )

        if scenario == "percentage_calc":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "calculator", "args": {"expression": "percentage_change(240, 300)"}, "id": "c1"}
                    ],
                )
            val = _extract_calc_value(str(tool_messages[-1].content))
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    f"Annual revenue increased by **{val}%** (from 240 million to 300 million).\n\n"
                    "### Calculations\n"
                    f"- `percentage_change(240, 300)` = **{val}%**"
                )
            )

        if scenario == "average_calc":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "calculator", "args": {"expression": "average(120, 145, 135, 160)"}, "id": "c1"}
                    ],
                )
            val = _extract_calc_value(str(tool_messages[-1].content))
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    f"The average quarterly latency is **{val} ms**.\n\n"
                    "### Calculations\n"
                    f"- `average(120, 145, 135, 160)` = **{val}**"
                )
            )

        if scenario == "mountains_multistep":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "Mount Everest height meters"}, "id": "c1"},
                        {"name": "web_search", "args": {"query": "K2 mountain height meters"}, "id": "c2"},
                    ],
                )
            if self._turn == 2:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "calculator", "args": {"expression": "8848.86 - 8611"}, "id": "c3"},
                        {"name": "calculator", "args": {"expression": "percentage(8848.86 - 8611, 8611)"}, "id": "c4"},
                    ],
                )
            diff_val = _extract_calc_value(str(tool_messages[-2].content))
            pct_val = _extract_calc_value(str(tool_messages[-1].content))
            sources = _extract_sources_markdown(tool_messages)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    f"**Mount Everest** (8,848.86 m) is **{diff_val} m** taller than **K2** (8,611 m), which is **{pct_val}%** of K2's height.\n\n"
                    "### Calculations\n"
                    f"- Difference: `8848.86 - 8611` = **{diff_val} m**\n"
                    f"- Percentage: `percentage(8848.86 - 8611, 8611)` = **{pct_val}%**\n\n"
                    "### Sources\n" + "\n".join(sources)
                )
            )

        if scenario == "framework_comparison":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "LangChain core focus use cases"}, "id": "c1"},
                        {"name": "web_search", "args": {"query": "LlamaIndex core focus use cases"}, "id": "c2"},
                    ],
                )
            sources = _extract_sources_markdown(tool_messages)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    "Both **LangChain** and **LlamaIndex** are popular LLM frameworks with distinct primary strengths.\n\n"
                    "### Key Findings\n"
                    "| Framework | Core Focus |\n|---|---|\n"
                    "| LangChain | Composable workflows, tool-calling agents, and stateful orchestration |\n"
                    "| LlamaIndex | Data ingestion, indexing, and RAG over private knowledge bases |\n\n"
                    "### Sources\n" + "\n".join(sources)
                )
            )

        if scenario == "math_accuracy":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "calculator", "args": {"expression": "(125 * 48) / 15 + sqrt(225)"}, "id": "c1"}
                    ],
                )
            val = _extract_calc_value(str(tool_messages[-1].content))
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    f"The exact result is **{val}**.\n\n"
                    "### Calculations\n"
                    f"- `(125 * 48) / 15 + sqrt(225)` = **{val}**"
                )
            )

        if scenario == "invalid_calc":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "calculator", "args": {"expression": "450 / 0"}, "id": "c1"}
                    ],
                )
            err = str(tool_messages[-1].content)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    "Division by **zero** is mathematically undefined, so this calculation cannot be completed.\n\n"
                    "### Limitations / Uncertainty\n"
                    f"- Tool returned: {err}"
                )
            )

        if scenario == "missing_info":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "Zephyrix Quantum Labs Inc Q4 2029 revenue"}, "id": "c1"}
                    ],
                )
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    "Reliable information for Q4 2029 revenue of Zephyrix Quantum Labs Inc. is **unavailable**.\n\n"
                    "### Limitations / Uncertainty\n"
                    "- The web search returned no relevant results, and future 2029 financial reports are not publicly available."
                )
            )

        if scenario == "tool_failure":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "global semiconductor sales index latest"}, "id": "c1"}
                    ],
                )
            err = str(tool_messages[-1].content)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    "Unable to retrieve the latest global semiconductor sales index because the web **search** tool encountered an **error**.\n\n"
                    "### Limitations / Uncertainty\n"
                    f"- Tool error reported: {err}\n"
                    "- No figures were fabricated."
                )
            )

        if scenario == "planets_complex":
            if self._turn == 1:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "web_search", "args": {"query": "Earth orbital period days NASA"}, "id": "c1"},
                        {"name": "web_search", "args": {"query": "Mars orbital period days NASA"}, "id": "c2"},
                    ],
                )
            if self._turn == 2:
                return AIMessage(
                    content="",
                    tool_calls=[
                        {"name": "calculator", "args": {"expression": "687 - 365.25"}, "id": "c3"},
                        {"name": "calculator", "args": {"expression": "round(687 / 365.25, 2)"}, "id": "c4"},
                    ],
                )
            diff_val = _extract_calc_value(str(tool_messages[-2].content))
            ratio_val = _extract_calc_value(str(tool_messages[-1].content))
            sources = _extract_sources_markdown(tool_messages)
            return AIMessage(
                content=(
                    "### Executive Summary\n"
                    f"**Mars** takes **{diff_val} days** longer than **Earth** to orbit the Sun (approximately **{ratio_val}x** Earth's orbital period).\n\n"
                    "### Key Findings\n"
                    "- Earth orbital period: ~365.25 days\n"
                    "- Mars orbital period: ~687 days\n\n"
                    "### Calculations\n"
                    f"- Difference: `687 - 365.25` = **{diff_val} days**\n"
                    f"- Ratio: `round(687 / 365.25, 2)` = **{ratio_val}x**\n\n"
                    "### Sources\n" + "\n".join(sources)
                )
            )

        return AIMessage(content="No scripted scenario matched this evaluation case.")


def generate_markdown_report(summary: EvalRunSummary) -> str:
    """Render an honest, structured Markdown evaluation report."""
    lines = [
        f"# AgentPilot AI Evaluation Report — `{summary.run_id}`",
        "",
        f"- **Timestamp (UTC)**: {summary.timestamp}",
        f"- **Mode**: `{summary.mode.value.upper()}` "
        + ("(Deterministic mocked LLM + search fixtures; real LangGraph loop & calculator)" if summary.mode == EvalMode.MOCK else "(Live Gemini LLM + real web search & calculator)"),
        f"- **Model**: `{summary.model_name}`",
        f"- **Total Tests**: {summary.total_tests}",
        f"- **Passed Tests**: {summary.passed_tests}",
        f"- **Failed Tests**: {summary.failed_tests}",
        f"- **Pass Rate**: **{summary.pass_rate:.2f}%** (`({summary.passed_tests} / {summary.total_tests}) × 100`)",
        "",
        "## Category Breakdown",
        "",
        "| Category | Passed | Failed | Total | Pass Rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for cat, stats in summary.category_breakdown.items():
        lines.append(
            f"| `{cat}` | {stats['passed']} | {stats['failed']} | {stats['total']} | {stats['pass_rate']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Individual Test Results",
            "",
            "| Test ID | Title | Status | Tools Used | Calls | Failure Reasons |",
            "|---|---|---|---|---:|---|",
        ]
    )
    for res in summary.results:
        status_label = "PASS" if res.passed else "FAIL"
        tools_str = ", ".join(res.actual_tools_used) if res.actual_tools_used else "None"
        reasons_str = "; ".join(res.failure_reasons) if res.failure_reasons else "-"
        lines.append(
            f"| `{res.test_id}` | {res.title} | **{status_label}** | {tools_str} | {res.tool_call_count} | {reasons_str} |"
        )

    lines.extend(["", "## Failure Patterns", ""])
    for pattern in summary.failure_patterns:
        lines.append(f"- {pattern}")

    lines.extend(["", "## Known Limitations", ""])
    for lim in summary.known_limitations:
        lines.append(f"- {lim}")

    lines.append("")
    return "\n".join(lines)


def save_evaluation_summary(summary: EvalRunSummary, results_dir: Path | str | None = None) -> EvalRunSummary:
    """Persist evaluation JSON and Markdown reports into evaluation/results/."""
    out_dir = Path(results_dir) if results_dir is not None else get_settings().evaluation_results_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    stem = f"eval_{summary.mode.value}_{summary.run_id}"
    json_file = out_dir / f"{stem}.json"
    md_file = out_dir / f"{stem}.md"

    updated = summary.model_copy(
        update={
            "json_path": str(json_file),
            "markdown_path": str(md_file),
        }
    )
    json_file.write_text(json.dumps(updated.model_dump(mode="json"), indent=2, ensure_ascii=False), encoding="utf-8")
    md_file.write_text(generate_markdown_report(updated), encoding="utf-8")
    return updated


def load_evaluation_history(results_dir: Path | str | None = None) -> list[EvalRunSummary]:
    """Load all persisted evaluation summaries, newest first."""
    out_dir = Path(results_dir) if results_dir is not None else get_settings().evaluation_results_dir
    if not out_dir.exists():
        return []

    summaries: list[EvalRunSummary] = []
    for path in sorted(out_dir.glob("eval_*.json"), reverse=True):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            summaries.append(EvalRunSummary.model_validate(raw))
        except (OSError, json.JSONDecodeError, ValueError):
            continue
    summaries.sort(key=lambda s: s.timestamp, reverse=True)
    return summaries


def run_evaluation(
    *,
    mode: EvalMode = EvalMode.MOCK,
    dataset_path: Path | str | None = None,
    results_dir: Path | str | None = None,
    trace_log_path: Path | str | None = None,
    settings: Settings | None = None,
    save_results: bool = True,
    log_traces: bool = True,
) -> EvalRunSummary:
    """Execute the full evaluation suite in either MOCK or INTEGRATION mode."""
    cfg = settings or get_settings(reload_env=True)
    cases = load_evaluation_dataset(dataset_path or cfg.evaluation_dataset_path)
    run_id = f"{time.strftime('%Y%m%d_%H%M%S', time.gmtime())}_{uuid.uuid4().hex[:6]}"
    tracer = TraceLogger(trace_log_path or cfg.trace_log_path)

    if mode == EvalMode.INTEGRATION:
        ready, msg = check_gemini_readiness(cfg)
        if not ready:
            raise RuntimeError(f"Cannot run integration evaluation: {msg}")
        live_llm = create_gemini_llm(cfg)
        model_label = cfg.gemini_model
    else:
        live_llm = None
        model_label = "deterministic-mock-llm (real LangGraph + calculator)"

    results: list[EvalCaseResult] = []
    for case in cases:
        t0 = time.perf_counter()
        if mode == EvalMode.MOCK:
            executor = AgentPilotExecutor(
                llm=DeterministicEvalLLM(case),
                settings=cfg,
                trace_logger=tracer,
                search_backend=_make_mock_search_backend(case),
                mode="mock",
                model_name=model_label,
            )
        else:
            search_backend = _make_mock_search_backend(case) if case.mock_simulate_search_failure else None
            executor = AgentPilotExecutor(
                llm=live_llm,
                settings=cfg,
                trace_logger=tracer,
                search_backend=search_backend,
                mode="integration",
                model_name=model_label,
            )

        execution = executor.run(case.user_input, log_traces=log_traces)
        had_tool_error = any(ev.status == ToolStatus.ERROR for ev in execution.tool_calls)

        passed, checks, reasons, matched_kw, missing_kw = evaluate_assertions(
            case,
            final_answer=execution.final_answer,
            actual_tools_used=execution.tools_used,
            tool_call_count=len(execution.tool_calls),
            execution_status=execution.status.value,
            had_tool_error=had_tool_error,
        )

        results.append(
            EvalCaseResult(
                test_id=case.test_id,
                category=case.category,
                title=case.title,
                user_input=case.user_input,
                expected_outcome=case.expected_outcome,
                expected_tools=case.expected_tools,
                actual_tools_used=execution.tools_used,
                tool_call_count=len(execution.tool_calls),
                required_keywords=case.required_keywords,
                matched_keywords=matched_kw,
                missing_keywords=missing_kw,
                actual_result=execution.final_answer,
                execution_id=execution.execution_id,
                execution_status=execution.status.value,
                passed=passed,
                checks=checks,
                failure_reasons=reasons,
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                mode=mode,
            )
        )

    total_tests = len(results)
    passed_tests = sum(1 for r in results if r.passed)
    failed_tests = total_tests - passed_tests
    pass_rate = compute_pass_rate(passed_tests, total_tests)

    known_limitations = (
        [
            "MOCK mode validates orchestration, tool invocation, AST calculator execution, error handling, tracing, and assertions deterministically; it does NOT measure Gemini reasoning quality or live web search recall.",
            "Run `--mode integration` with a valid GEMINI_API_KEY in .env to evaluate real LLM tool selection and live search performance.",
        ]
        if mode == EvalMode.MOCK
        else [
            "Live web search results vary over time and can be affected by DuckDuckGo rate limits or network outages.",
            "Keyword and numeric assertions may be sensitive to paraphrasing or differing data sources.",
            "EVAL-11 uses a controlled simulated search outage backend even in integration mode to test resilience deterministically.",
        ]
    )

    summary = EvalRunSummary(
        run_id=run_id,
        mode=mode,
        model_name=model_label,
        total_tests=total_tests,
        passed_tests=passed_tests,
        failed_tests=failed_tests,
        pass_rate=pass_rate,
        category_breakdown=compute_category_breakdown(results),
        failure_patterns=identify_failure_patterns(results),
        known_limitations=known_limitations,
        results=results,
    )

    if save_results:
        summary = save_evaluation_summary(summary, results_dir=results_dir or cfg.evaluation_results_dir)
    return summary
