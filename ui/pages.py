"""Integrated AgentPilot AI pages upgraded for ContentVerse AI (Aurora theme).

Preserves all original functions (`render_dashboard`, `render_ai_workspace`,
`render_tool_library`, `render_execution_traces`, `render_evaluation_lab`,
`render_project_info`) while adding:
- Text-to-Speech playback inside AI Chat Workspace
- Tool-use, response quality, and execution latency metrics in Evaluation Center
- Task-type filtering (`agent`, `vision`, `voice`, `content_pipeline`) in Execution History
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from agent import run_agent
from config.settings import Settings
from core.prompts import get_customization_metadata
from core.schemas import EvalMode, ExecutionStatus
from evaluation.evaluator import load_evaluation_dataset, load_evaluation_history, run_evaluation
from services.voice_service import synthesize_speech
from tools.calculator import CalculatorInput, calculate_expression
from tools.web_search import WebSearchInput, run_web_search
from tracing.trace_reader import get_trace_metrics, group_executions, read_trace_events
from ui.components import (
    render_empty_state,
    render_execution_timeline,
    render_html,
    render_metric_card,
    render_section_header,
    render_source_cards,
    status_pill_html,
    style_plotly_figure,
)
from ui.overview_page import render_overview


def _recompute_eval_counts(run: Any) -> tuple[int, int, int, float]:
    """Recompute total, passed, failed, and pass rate directly from individual test results."""
    results = getattr(run, "results", []) or []
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    rate = round((passed / total) * 100.0, 2) if total > 0 else 0.0
    return total, passed, failed, rate


def _compute_eval_quality_breakdown(run: Any) -> dict[str, Any]:
    """Compute real tool-use accuracy, response quality, and latency from saved eval results."""
    results = getattr(run, "results", []) or []
    if not results:
        return {
            "tool_use_rate": 0.0,
            "response_quality_rate": 0.0,
            "avg_latency_ms": 0.0,
            "tool_use_total": 0,
            "quality_total": 0,
        }

    tool_checks: list[bool] = []
    quality_checks: list[bool] = []
    durations: list[float] = []

    for r in results:
        checks = getattr(r, "checks", {}) or {}
        if "expected_tools_used" in checks:
            tool_checks.append(bool(checks["expected_tools_used"]))
        if "min_tool_calls_met" in checks:
            tool_checks.append(bool(checks["min_tool_calls_met"]))

        for q_key in ("required_keywords_present", "required_evidence_present", "numeric_accuracy", "no_forbidden_keywords", "graceful_error_handling"):
            if q_key in checks:
                quality_checks.append(bool(checks[q_key]))

        if getattr(r, "duration_ms", None) is not None:
            durations.append(float(r.duration_ms))

    tool_rate = round((sum(tool_checks) / len(tool_checks)) * 100.0, 1) if tool_checks else 0.0
    qual_rate = round((sum(quality_checks) / len(quality_checks)) * 100.0, 1) if quality_checks else 0.0
    avg_lat = round(sum(durations) / len(durations), 1) if durations else 0.0
    return {
        "tool_use_rate": tool_rate,
        "response_quality_rate": qual_rate,
        "avg_latency_ms": avg_lat,
        "tool_use_total": len(tool_checks),
        "quality_total": len(quality_checks),
    }


# ---------------------------------------------------------------------------
# 1. Dashboard (delegates to Aurora Overview)
# ---------------------------------------------------------------------------
def render_dashboard(settings: Settings, gemini_ready: bool, gemini_msg: str) -> None:
    render_overview(settings, gemini_ready, gemini_msg)


# ---------------------------------------------------------------------------
# 2. AI Chat Workspace (Existing AgentPilot AI + optional TTS Listen)
# ---------------------------------------------------------------------------
def render_ai_workspace(settings: Settings, gemini_ready: bool) -> None:
    render_html(
        '<div class="cv-pipe">'
        '<span class="cv-pipe-node">Task Analysis</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Tool Selection</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Tool Execution</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Result Analysis</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Final Report</span>'
        '</div>'
    )

    if not gemini_ready:
        st.warning(
            "**Gemini API key not configured.** Add `GEMINI_API_KEY` and "
            "`GEMINI_MODEL=gemini-3.5-flash-lite` to `.env` or Streamlit Cloud Secrets to run the live autonomous agent. "
            "ContentVerse AI never silently substitutes a mock LLM when live mode fails."
        )

    render_section_header("Autonomous Research & Analysis", f"Mode: LIVE · Model: {settings.gemini_model}")
    suggestions = [
        "Research the populations of India and China, calculate the difference, and provide a structured comparison.",
        "Look up the heights of Mount Everest and K2 in meters, calculate how much taller Everest is and the percentage difference.",
        "Calculate the percentage increase from 240 million to 300 million and the average of 120, 145, 135, and 160.",
    ]
    chip_labels = [
        "India vs China Population Diff",
        "Everest vs K2 Height Analysis",
        "Revenue % & Latency Average",
    ]
    chip_cols = st.columns(3)
    for idx, (col, text, label) in enumerate(zip(chip_cols, suggestions, chip_labels)):
        with col:
            if st.button(label, key=f"ws_chip_{idx}", width="stretch"):
                st.session_state["workspace_prompt"] = text

    task_input = st.text_area(
        "Task prompt",
        key="workspace_prompt",
        height=105,
        label_visibility="collapsed",
        placeholder="Describe your research or calculation task (e.g., Research the populations of India and China, calculate the difference, and summarize the comparison.)",
    )

    act_col, meta_col = st.columns([1.2, 3.1])
    with act_col:
        execute_clicked = st.button(
            "Execute Agent",
            type="primary",
            width="stretch",
            disabled=not gemini_ready,
            key="ws_exec_btn",
        )
    with meta_col:
        render_html(
            f'<div style="padding-top:0.48rem;font-size:0.78rem;color:var(--cv-text-soft);">'
            f'{status_pill_html("live", "LIVE")} &nbsp; Max {settings.agent_max_iterations} iterations · '
            f'Tools: <code>web_search</code>, <code>calculator</code> · Traces: <code>{settings.trace_log_path.name}</code>'
            f'</div>'
        )

    if execute_clicked:
        if not task_input or not task_input.strip():
            st.error("Please enter a research or calculation task first.")
        else:
            progress_box = st.status("Executing AgentPilot AI pipeline…", expanded=True)

            def _on_progress(event: dict[str, Any]) -> None:
                label = str(event.get("label") or event.get("phase") or "Working…")
                phase = event.get("phase")
                if phase == "tool_end" and event.get("status") == "error":
                    progress_box.write(f"FAILED — {label}")
                elif phase == "tool_end":
                    progress_box.write(f"DONE — {label}")
                else:
                    progress_box.write(f"• {label}")

            result = run_agent(
                task_input.strip(),
                settings=settings,
                log_traces=True,
                on_event=_on_progress,
            )
            final_state = "complete" if result.status != ExecutionStatus.ERROR else "error"
            progress_box.update(
                label=f"Execution {result.status.value.upper()} in {result.duration_ms:.0f} ms ({len(result.tool_calls)} tool calls)",
                state=final_state,
                expanded=False,
            )
            st.session_state["workspace_result"] = result
            st.session_state["workspace_tts_audio"] = None

    result = st.session_state.get("workspace_result")
    if result is None:
        render_empty_state(
            "AgentPilot AI is standing by",
            "Ask a question requiring live web research, exact math, or multi-step synthesis. Every tool invocation and source URL is tracked transparently.",
            icon_name="chat",
        )
        return

    st.markdown("---")
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        accent = "teal" if result.status == ExecutionStatus.SUCCESS else ("coral" if result.status == ExecutionStatus.PARTIAL else "peach")
        render_metric_card("Status", result.status.value.upper(), result.execution_id, accent=accent, icon_name="check")
    with m2:
        render_metric_card("Tool Calls", str(len(result.tool_calls)), ", ".join(result.tools_used) or "None", accent="lime", icon_name="calculator")
    with m3:
        render_metric_card("Iterations", f"{result.iterations}/{settings.agent_max_iterations}", "Loop guard active", accent="ink", icon_name="layers")
    with m4:
        render_metric_card("Duration", f"{result.duration_ms:.0f} ms", f"Mode: {result.mode.upper()}", accent="peach", icon_name="history")

    resp_col, src_col = st.columns([1.6, 1.0])
    with resp_col:
        render_section_header("Final Response", f"Model: {result.model_name or settings.gemini_model}")
        if result.status == ExecutionStatus.ERROR:
            st.error(result.final_answer)
        else:
            with st.container(border=True):
                st.markdown(result.final_answer)
            b1, b2 = st.columns([1.1, 1.2])
            with b1:
                if st.button("Listen to Response (TTS)", key="ws_listen_btn", width="stretch"):
                    with st.spinner("Generating spoken audio…"):
                        tts_res = synthesize_speech(result.final_answer, settings=settings, log_traces=True)
                    if tts_res.ok:
                        st.session_state["workspace_tts_audio"] = tts_res.audio_bytes
                    else:
                        st.error(tts_res.error_message or "TTS failed.")
            with b2:
                st.download_button(
                    "Download Report (.md)",
                    data=result.final_answer.encode("utf-8"),
                    file_name=f"contentverse_agent_{result.execution_id}.md",
                    mime="text/markdown",
                    width="stretch",
                )
            ws_audio = st.session_state.get("workspace_tts_audio")
            if ws_audio:
                st.audio(ws_audio, format="audio/mp3")

    with src_col:
        render_section_header("Sources", f"{len(result.sources)} unique URL(s)")
        render_source_cards(result.sources)

    render_execution_timeline(
        result.tool_calls,
        iterations=result.iterations,
        max_iterations=settings.agent_max_iterations,
    )


# ---------------------------------------------------------------------------
# 3. Tool Library (preserved & accessible inside Evaluation Center)
# ---------------------------------------------------------------------------
def render_tool_library(settings: Settings) -> None:
    metrics = get_trace_metrics(settings.trace_log_path)
    counts = metrics["tools_breakdown"]

    c1, c2 = st.columns(2, gap="large")
    with c1:
        ws_calls = counts.get("web_search", 0)
        render_html(
            f'<div class="cv-card cv-metric-accent" style="margin-bottom:0.8rem;">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">'
            f'<span style="font-family:var(--cv-display);font-size:1.05rem;font-weight:700;color:var(--cv-text);">Web Search (<code>web_search</code>)</span>'
            f'{status_pill_html("available", "AVAILABLE")}'
            f'</div>'
            f'<p style="font-size:0.84rem;color:var(--cv-text-soft);margin-bottom:0.6rem;">'
            f'Searches the internet via <strong>{settings.search_provider.upper()}</strong> for current facts, statistics, '
            f'and source URLs. Handles empty queries, timeouts, rate limits, and network failures safely.</p>'
            f'<div class="cv-status-row"><span>Recorded Invocations</span><strong>{ws_calls}</strong></div>'
            f'<div class="cv-status-row"><span>Max Results Default</span><strong>{settings.search_max_results}</strong></div>'
            f'</div>'
        )
        with st.expander("Input Schema & Example"):
            st.code(json.dumps(WebSearchInput.model_json_schema(), indent=2), language="json")
            st.code('web_search(query="India population UN estimate", max_results=3)', language="python")

        render_section_header("Interactive Search Test", "Calls real configured provider")
        ws_q = st.text_input("Query", value="Python programming language founding year", key="tl_ws_q")
        ws_n = st.slider("Max results", 1, 10, 3, key="tl_ws_n")
        if st.button("Run Web Search", key="tl_ws_btn"):
            with st.spinner("Searching…"):
                resp = run_web_search(ws_q, max_results=ws_n, settings=settings)
            if resp.ok:
                st.code(resp.to_agent_text(), language="text")
            else:
                st.error(resp.error or "Search failed.")

    with c2:
        calc_calls = counts.get("calculator", 0)
        render_html(
            f'<div class="cv-card cv-metric-amber" style="margin-bottom:0.8rem;">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">'
            f'<span style="font-family:var(--cv-display);font-size:1.05rem;font-weight:700;color:var(--cv-text);">Safe AST Calculator (<code>calculator</code>)</span>'
            f'{status_pill_html("available", "AVAILABLE")}'
            f'</div>'
            f'<p style="font-size:0.84rem;color:var(--cv-text-soft);margin-bottom:0.6rem;">'
            f'Parses and evaluates mathematical expressions with Python&#39;s <code>ast</code> module (never unrestricted <code>eval()</code>). '
            f'Supports arithmetic, percentages, percentage change, averages, medians, roots, and logs.</p>'
            f'<div class="cv-status-row"><span>Recorded Invocations</span><strong>{calc_calls}</strong></div>'
            f'<div class="cv-status-row"><span>Division-by-Zero Guard</span><strong>ENABLED</strong></div>'
            f'</div>'
        )
        with st.expander("Input Schema & Example"):
            st.code(json.dumps(CalculatorInput.model_json_schema(), indent=2), language="json")
            st.code('calculator(expression="percentage_change(240, 300)")', language="python")

        render_section_header("Interactive Calculator Test", "Runs offline safely")
        calc_expr = st.text_input("Expression", value="1428627663 - 1425671352", key="tl_calc_expr")
        if st.button("Run Calculator", key="tl_calc_btn", type="primary"):
            calc_resp = calculate_expression(calc_expr)
            if calc_resp.ok:
                st.success(f"`{calc_resp.expression}` = **{calc_resp.formatted_result}**")
            else:
                st.error(calc_resp.error or "Invalid expression.")
        st.caption("Try: `percentage_change(240, 300)` · `average(120, 145, 135, 160)` · `450 / 0`")


# ---------------------------------------------------------------------------
# 4. Execution History & Tracing
# ---------------------------------------------------------------------------
def render_execution_traces(settings: Settings) -> None:
    events = read_trace_events(settings.trace_log_path)
    all_execs = group_executions(events)

    f1, f2, f3, f4 = st.columns([1.05, 1, 1, 1.8])
    with f1:
        type_filter = st.selectbox("Task Type", ["All", "agent", "vision", "voice", "content_pipeline"])
    with f2:
        mode_filter = st.selectbox("Mode", ["All", "live", "mock", "integration"])
    with f3:
        status_filter = st.selectbox("Status", ["All", "success", "partial", "error", "max_iterations"])
    with f4:
        search_filter = st.text_input("Filter by task or ID", placeholder="e.g. India, vis-, cnt-, exec-...")

    filtered = []
    for ex in all_execs:
        if type_filter != "All" and ex.get("task_type", "agent") != type_filter:
            continue
        if mode_filter != "All" and ex["mode"] != mode_filter:
            continue
        if status_filter != "All" and ex["final_status"] != status_filter:
            continue
        if search_filter.strip():
            needle = search_filter.strip().lower()
            if needle not in ex["user_task"].lower() and needle not in ex["execution_id"].lower():
                continue
        filtered.append(ex)

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        render_metric_card("Executions", str(len(filtered)), settings.trace_log_path.name, accent="ink", icon_name="history")
    with m2:
        render_metric_card("Tool Calls", str(sum(x["total_tool_calls"] for x in filtered)), "Observed events", accent="teal", icon_name="calculator")
    with m3:
        render_metric_card("Successful Calls", str(sum(x["successful_tool_calls"] for x in filtered)), "Status: SUCCESS", accent="lime", icon_name="check")
    with m4:
        render_metric_card("Failed Calls", str(sum(x["failed_tool_calls"] for x in filtered)), "Status: ERROR", accent="coral", icon_name="alert")

    render_section_header("Execution Ledger", "Read directly from logs/agent_traces.jsonl (secrets redacted)")
    if not filtered:
        render_empty_state(
            "No matching execution records",
            "Try loosening your filters or run a task inside any ContentVerse studio.",
            icon_name="history",
        )
        return

    df_exec = pd.DataFrame(
        [
            {
                "Execution ID": ex["execution_id"],
                "Task Type": ex.get("task_type", "agent").replace("_", " ").title(),
                "Timestamp (UTC)": ex["timestamp"][:19].replace("T", " "),
                "Mode": ex["mode"].upper(),
                "Status": ex["final_status"].upper(),
                "Tools": ", ".join(ex["tools_used"]) or "none",
                "Duration (ms)": ex["duration_ms"] if ex["duration_ms"] is not None else "—",
                "Task": (ex["user_task"][:54] + "…") if len(ex["user_task"]) > 54 else ex["user_task"],
            }
            for ex in filtered
        ]
    )
    st.dataframe(df_exec, hide_index=True, width="stretch", height=255)

    selected_id = st.selectbox(
        "Inspect Execution Record",
        options=[ex["execution_id"] for ex in filtered],
        format_func=lambda eid: next(
            f"{e['execution_id']} | {e.get('task_type', 'agent').upper()} | {e['final_status'].upper()} | {e['user_task'][:52]}"
            for e in filtered
            if e["execution_id"] == eid
        ),
    )
    chosen = next(ex for ex in filtered if ex["execution_id"] == selected_id)
    render_html(
        f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;margin:0.35rem 0 0.6rem 0;">'
        f'{status_pill_html(chosen["final_status"], chosen["final_status"].upper())}'
        f'{status_pill_html("ink", chosen.get("task_type", "agent").replace("_", " ").upper())}'
        f'{status_pill_html("neutral", chosen["mode"].upper())}'
        f'<span style="color:var(--cv-muted);font-family:var(--cv-mono);font-size:0.74rem;">'
        f'ID: {chosen["execution_id"]} · Duration: {chosen["duration_ms"]} ms'
        f'</span>'
        f'</div>'
    )
    st.markdown(f"**Task:** {chosen['user_task']}")
    if chosen.get("error_message"):
        st.error(chosen["error_message"])

    tool_evs = [ev for ev in chosen["events"] if ev["tool_name"] != "__execution__"]
    if not tool_evs:
        st.info("No tool invocations were recorded for this execution.")
    else:
        for ev in tool_evs:
            dur = f"{ev['duration_ms']:.0f} ms" if ev.get("duration_ms") is not None else "—"
            with st.expander(f"Step {ev['step_number']} · {ev['tool_name']} · {ev['status'].upper()} · {dur}", expanded=True):
                st.caption(ev["selection_reason"])
                c_in, c_out = st.columns([1, 1.35])
                with c_in:
                    st.code(
                        json.dumps(ev["tool_input"], indent=2)
                        if isinstance(ev["tool_input"], dict)
                        else str(ev["tool_input"]),
                        language="json",
                    )
                with c_out:
                    st.code(ev["tool_output"], language="text")


# ---------------------------------------------------------------------------
# 5. Evaluation Center (Upgraded AgentPilot Eval + Tool Library)
# ---------------------------------------------------------------------------
def render_evaluation_lab(settings: Settings, gemini_ready: bool) -> None:
    dataset = load_evaluation_dataset(settings.evaluation_dataset_path)
    st.caption(
        f"Benchmark suite: **{len(dataset)} real test cases** loaded from `{settings.evaluation_dataset_path.name}`. "
        "Mock and live integration runs are strictly separated."
    )

    tab_live, tab_mock, tab_tools, tab_arch = st.tabs(
        [
            "LIVE INTEGRATION EVAL",
            "MOCK EVALUATION (Offline)",
            "Tool Library & Testers",
            "Agent Architecture & AI-6",
        ]
    )
    history = load_evaluation_history(settings.evaluation_results_dir)

    with tab_live:
        st.info(
            f"Runs all {len(dataset)} benchmark cases against **live Gemini (`{settings.gemini_model}`)** "
            "and **real web search + calculator tools**. (`EVAL-11` injects a simulated search outage to test resilience.)"
        )
        if not gemini_ready:
            st.warning("Configure `GEMINI_API_KEY` before running Live Integration Evaluation.")
        if st.button(
            "Run Live Integration Evaluation",
            type="primary",
            disabled=not gemini_ready,
            key="run_live_eval",
        ):
            with st.spinner(f"Executing live benchmark with {settings.gemini_model} (1–2 minutes)…"):
                try:
                    summary = run_evaluation(
                        mode=EvalMode.INTEGRATION,
                        settings=settings,
                        save_results=True,
                        log_traces=True,
                    )
                    st.success(f"Live evaluation complete: {summary.passed_tests}/{summary.total_tests} ({summary.pass_rate:.2f}%)")
                    history = load_evaluation_history(settings.evaluation_results_dir)
                except Exception as exc:
                    st.error(str(exc))
        _render_eval_results_block([h for h in history if h.mode == EvalMode.INTEGRATION], "integration")

    with tab_mock:
        st.info(
            "Uses deterministic scripted tool calls and search fixtures against the **real LangGraph loop**, "
            "**real AST calculator**, and **real JSONL tracer**. Never mixed with live evaluation scores."
        )
        if st.button("Run Mock Evaluation (12 Cases)", type="primary", key="run_mock_eval"):
            with st.spinner("Running offline deterministic benchmark…"):
                summary = run_evaluation(mode=EvalMode.MOCK, settings=settings, save_results=True, log_traces=True)
            st.success(f"Mock evaluation complete: {summary.passed_tests}/{summary.total_tests} ({summary.pass_rate:.2f}%)")
            history = load_evaluation_history(settings.evaluation_results_dir)
        _render_eval_results_block([h for h in history if h.mode == EvalMode.MOCK], "mock")

    with tab_tools:
        render_tool_library(settings)

    with tab_arch:
        render_project_info(settings)


def _render_eval_results_block(runs: list[Any], key_prefix: str) -> None:
    if not runs:
        label = "live integration" if key_prefix == "integration" else "mock"
        render_empty_state(
            f"No {label} evaluation runs yet",
            "Click the Run button above to execute the real 12-case benchmark and populate verified telemetry.",
            icon_name="evaluation",
        )
        return

    selected_idx = st.selectbox(
        "Evaluation History",
        options=list(range(len(runs))),
        key=f"eval_hist_{key_prefix}",
        format_func=lambda i: (
            f"{runs[i].run_id}  |  {_recompute_eval_counts(runs[i])[1]}/{_recompute_eval_counts(runs[i])[0]} "
            f"({_recompute_eval_counts(runs[i])[3]:.2f}%)  |  {runs[i].model_name}"
        ),
    )
    current = runs[selected_idx]
    total_n, passed_n, failed_n, pass_rate = _recompute_eval_counts(current)
    q_stats = _compute_eval_quality_breakdown(current)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_metric_card("Total / Passed", f"{passed_n}/{total_n}", f"{failed_n} failed", accent="teal", icon_name="check")
    with k2:
        render_metric_card("Success Rate", f"{pass_rate:.2f}%", f"{current.mode.value.upper()} RUN", accent="ink", icon_name="evaluation")
    with k3:
        render_metric_card(
            "Tool-Use Eval",
            f"{q_stats['tool_use_rate']:.1f}%",
            f"{q_stats['tool_use_total']} tool assertions",
            accent="lime",
            icon_name="calculator",
        )
    with k4:
        render_metric_card(
            "Response Quality",
            f"{q_stats['response_quality_rate']:.1f}%",
            f"Avg latency: {q_stats['avg_latency_ms']:.0f} ms",
            accent="coral",
            icon_name="history",
        )

    c_bar, c_pie = st.columns([1.45, 1.0])
    with c_bar:
        render_section_header("Pass Rate by Category", f"Run {current.run_id}")
        cat_rows = [
            {"Category": cat.replace("_", " ").title(), "Pass Rate (%)": stats["pass_rate"]}
            for cat, stats in current.category_breakdown.items()
        ]
        fig_bar = px.bar(
            pd.DataFrame(cat_rows),
            x="Pass Rate (%)",
            y="Category",
            orientation="h",
            range_x=[0, 116],
            color="Pass Rate (%)",
            color_continuous_scale=["#B42318", "#C9512C", "#C58F21", "#14534B"],
            text="Pass Rate (%)",
        )
        fig_bar.update_traces(
            texttemplate="%{text:.0f}%",
            textposition="outside",
            marker_line_width=0,
        )
        fig_bar.update_layout(coloraxis_showscale=False)
        style_plotly_figure(fig_bar, height=340)
        st.plotly_chart(fig_bar, width="stretch")

    with c_pie:
        from ui.theme import get_theme_palette

        p = get_theme_palette()
        render_section_header("Overall Outcome", f"{passed_n} passed · {failed_n} failed")
        fig_donut = go.Figure(
            data=[
                go.Pie(
                    labels=["Passed", "Failed"],
                    values=[passed_n, failed_n],
                    hole=0.66,
                    marker=dict(colors=[p["accent"], p["danger"]], line=dict(color=p["surface"], width=2)),
                    textinfo="label+value",
                    textfont=dict(color=p["text"], size=12),
                )
            ]
        )
        style_plotly_figure(fig_donut, height=340)
        st.plotly_chart(fig_donut, width="stretch")

    render_section_header("Individual Test Cases", "Real expected vs actual outcomes")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Test ID": r.test_id,
                    "Title": r.title,
                    "Status": "PASS" if r.passed else "FAIL",
                    "Expected Tools": ", ".join(r.expected_tools) or "none",
                    "Actual Tools": ", ".join(r.actual_tools_used) or "none",
                    "Calls": r.tool_call_count,
                    "Latency (ms)": r.duration_ms,
                }
                for r in current.results
            ]
        ),
        hide_index=True,
        width="stretch",
    )

    with st.expander("Inspect Individual Test Outcomes"):
        for r in current.results:
            pill = status_pill_html("pass" if r.passed else "fail", "PASS" if r.passed else "FAIL")
            st.markdown(f"{pill} &nbsp; **{r.test_id} — {r.title}** (`{r.category}`)", unsafe_allow_html=True)
            st.caption(f"Input: {r.user_input}")
            st.markdown(f"- **Expected:** {r.expected_outcome}")
            st.markdown(f"- **Tools:** expected `{r.expected_tools}` · actual `{r.actual_tools_used}` ({r.tool_call_count} call(s)) · `{r.duration_ms:.0f} ms`")
            if r.failure_reasons:
                st.error("; ".join(r.failure_reasons))
            st.markdown(r.actual_result)
            st.markdown("---")

    fc, lc = st.columns(2)
    with fc:
        render_section_header("Failure Analysis")
        for pat in current.failure_patterns:
            st.markdown(f"- {pat}")
    with lc:
        render_section_header("Known Limitations")
        for lim in current.known_limitations:
            st.markdown(f"- {lim}")


# ---------------------------------------------------------------------------
# 6. Project Information (preserved & accessible in Evaluation Center tab)
# ---------------------------------------------------------------------------
def render_project_info(settings: Settings) -> None:
    meta = get_customization_metadata()
    render_section_header("Autonomous Execution Pipeline", "LangGraph StateGraph")
    render_html(
        '<div class="cv-pipe">'
        '<span class="cv-pipe-node">User Request</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Task Analysis</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Agent Decision</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Tool Selection</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Tool Execution</span><span class="cv-pipe-arrow">→</span>'
        '<span class="cv-pipe-node">Final Response</span>'
        '</div>'
    )

    c1, c2 = st.columns(2)
    with c1:
        render_section_header("AI-6 Customization")
        render_html(
            f'<div class="cv-card cv-metric-accent">'
            f'<p><strong>Persona:</strong> {meta["persona_name"]}</p>'
            f'<p><strong>Method:</strong> {meta["customization_type"]}</p>'
            f'<p style="color:var(--cv-text-soft);font-size:0.86rem;">{meta["strategy_summary"]}</p>'
            f'</div>'
        )
        for d in meta["core_directives"]:
            st.markdown(f"- {d}")

    with c2:
        render_section_header("AI-7 Evaluation Methodology")
        render_html(
            '<div class="cv-card cv-metric-amber">'
            '<p><strong>Suite Size:</strong> 12 structured benchmark cases</p>'
            '<p><strong>Formula:</strong> <code>Pass Rate = (Passed / Total) × 100</code></p>'
            '<p style="color:var(--cv-text-soft);font-size:0.86rem;">'
            'MOCK and LIVE INTEGRATION evaluation runs are strictly separated, never combined, '
            'and persisted as JSON + Markdown reports inside <code>evaluation/results/</code>.'
            '</p>'
            '</div>'
        )
