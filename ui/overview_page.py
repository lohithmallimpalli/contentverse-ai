"""Overview page — open-paper editorial hero with original ContentVerse character & live KPIs."""

from __future__ import annotations

from typing import Any, Callable

import pandas as pd
import plotly.express as px
import streamlit as st

from config.settings import Settings
from core.llm import verify_gemini_connectivity
from core.schemas import EvalMode
from evaluation.evaluator import load_evaluation_history
from tracing.trace_reader import get_trace_metrics
from ui.components import (
    render_empty_state,
    render_html,
    render_section_header,
    render_studio_card,
    status_pill_html,
    style_plotly_figure,
)
from ui.icons import STUDIO_CHARACTER_SVG, WAVY_UNDERLINE_SVG
from ui.theme import get_theme_palette


def _recompute_eval_counts(run: Any) -> tuple[int, int, int, float]:
    results = getattr(run, "results", []) or []
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    rate = round((passed / total) * 100.0, 2) if total > 0 else 0.0
    return total, passed, failed, rate


def render_overview(
    settings: Settings,
    gemini_ready: bool,
    gemini_msg: str,
    on_navigate: Callable[[str], None] | None = None,
) -> None:
    """Render the open-paper editorial Overview with original companion character & real data."""
    p = get_theme_palette()
    metrics = get_trace_metrics(settings.trace_log_path)
    history = load_evaluation_history(settings.evaluation_results_dir)
    latest_real = next((h for h in history if h.mode == EvalMode.INTEGRATION), None)
    latest_mock = next((h for h in history if h.mode == EvalMode.MOCK), None)

    conn_label = "Gemini Online" if gemini_ready else "API Key Required"

    # Clean multimodal capability strip (replaces magazine issue line)
    render_html(
        f'<div class="cv-press-masthead">'
        f'<span class="cv-cap-dot" style="color:{p["accent"]};">●</span> &nbsp;VISION &nbsp;&nbsp;·&nbsp;&nbsp; '
        f'<span class="cv-cap-dot" style="color:{p["accent_2"]};">●</span> &nbsp;VOICE &nbsp;&nbsp;·&nbsp;&nbsp; '
        f'<span class="cv-cap-dot" style="color:{p["gold"]};">●</span> &nbsp;AI AGENT &nbsp;&nbsp;·&nbsp;&nbsp; '
        f'CONTENT PIPELINE'
        f'</div>'
        f'<div class="cv-press-bar">'
        f'<div class="cv-press-brand">'
        f'<span class="cv-press-badge">ContentVerse</span>'
        f'<span class="cv-press-sub">The Creative Press</span>'
        f'</div>'
        f'{status_pill_html("success" if gemini_ready else "error", conn_label.upper())}'
        f'</div>'
    )

    # True floating, compact, tilted clickable SVG stickers orbiting Pip (zero wide boxes!)
    sticker_vision = (
        '<a class="cv-sticker cv-pos-vision cv-delay-1" href="?page=Vision+Studio" target="_self" aria-label="Open Vision Studio">'
        '<span class="cv-sticker-inner">'
        '<svg width="46" height="38" viewBox="0 0 46 38" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="1.5" y="1.5" width="43" height="35" rx="8" fill="#FFFFFF" stroke="#14534B" stroke-width="2.4"/>'
        '<rect x="6" y="6" width="34" height="20" rx="4" fill="#E3EFEA"/>'
        '<circle cx="15" cy="13.5" r="3.2" fill="#C9512C"/>'
        '<path d="M6 23L16 14.5L23.5 20L31 12.5L40 23V26H6V23Z" fill="#14534B"/>'
        '<circle cx="23" cy="31" r="1.7" fill="#C58F21"/>'
        '</svg>'
        '</span><span class="cv-sticker-tip">Vision Studio</span></a>'
    )
    sticker_chat = (
        '<a class="cv-sticker cv-pos-chat cv-delay-2" href="?page=AI+Chat+Workspace" target="_self" aria-label="Open AI Chat Workspace">'
        '<span class="cv-sticker-inner">'
        '<svg width="38" height="38" viewBox="0 0 38 38" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="19" cy="19" r="17.5" fill="#14534B"/>'
        '<path d="M11 13.5A2.5 2.5 0 0 1 13.5 11h11A2.5 2.5 0 0 1 27 13.5v7A2.5 2.5 0 0 1 24.5 23H16l-4 3.5V23a2.5 2.5 0 0 1-1-2V13.5Z" fill="#FAF8F3"/>'
        '<circle cx="15.5" cy="17" r="1.4" fill="#14534B"/>'
        '<circle cx="19.5" cy="17" r="1.4" fill="#14534B"/>'
        '<circle cx="23.5" cy="17" r="1.4" fill="#C9512C"/>'
        '</svg>'
        '</span><span class="cv-sticker-tip">AI Chat Agent</span></a>'
    )
    sticker_history = (
        '<a class="cv-sticker cv-pos-history cv-delay-3" href="?page=Execution+History" target="_self" aria-label="Open Execution History">'
        '<span class="cv-sticker-inner">'
        '<svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="18" cy="18" r="16.5" fill="#FFFFFF" stroke="#181715" stroke-width="2.2"/>'
        '<path d="M18 9.5V18L23.5 21.2" stroke="#C9512C" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="18" cy="18" r="2" fill="#181715"/>'
        '</svg>'
        '</span><span class="cv-sticker-tip">Execution History</span></a>'
    )
    sticker_pipe = (
        '<a class="cv-sticker cv-pos-pipe cv-delay-4" href="?page=Content+Pipeline" target="_self" aria-label="Open Content Pipeline">'
        '<span class="cv-sticker-inner">'
        '<svg width="68" height="28" viewBox="0 0 68 28" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="1" y="1" width="66" height="26" rx="13" fill="#14534B"/>'
        '<text x="34" y="18" text-anchor="middle" font-family="JetBrains Mono, monospace" '
        'font-size="10.5" font-weight="700" fill="#FAF8F3" letter-spacing="0.06em">WRITE</text>'
        '</svg>'
        '</span><span class="cv-sticker-tip">Content Pipeline</span></a>'
    )
    sticker_voice = (
        '<a class="cv-sticker cv-pos-voice cv-delay-5" href="?page=Voice+Studio" target="_self" aria-label="Open Voice Studio">'
        '<span class="cv-sticker-inner">'
        '<svg width="40" height="40" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="20" cy="20" r="18.5" fill="#C9512C"/>'
        '<rect x="16" y="10" width="8" height="12.5" rx="4" fill="#FFFFFF"/>'
        '<path d="M12.5 19.5a7.5 7.5 0 0 0 15 0M20 27v3.5M16 30.5h8" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>'
        '</svg>'
        '</span><span class="cv-sticker-tip">Voice Studio</span></a>'
    )
    sticker_eval = (
        '<a class="cv-sticker cv-pos-eval cv-delay-6" href="?page=Evaluation+Center" target="_self" aria-label="Open Evaluation Center">'
        '<span class="cv-sticker-inner">'
        '<svg width="46" height="32" viewBox="0 0 46 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="1.5" y="1.5" width="43" height="29" rx="7" fill="#FFFFFF" stroke="#181715" stroke-width="2"/>'
        '<rect x="8" y="17" width="6" height="8" rx="1.5" fill="#C58F21"/>'
        '<rect x="17" y="11" width="6" height="14" rx="1.5" fill="#14534B"/>'
        '<rect x="26" y="7" width="6" height="18" rx="1.5" fill="#C9512C"/>'
        '<rect x="35" y="14" width="4.5" height="11" rx="1.2" fill="#14534B" fill-opacity="0.45"/>'
        '</svg>'
        '</span><span class="cv-sticker-tip">Evaluation Center</span></a>'
    )

    render_html(
        f'<div class="cv-orbit-stage">'
        f'{sticker_vision}{sticker_chat}{sticker_history}'
        f'<div class="cv-orbit-center">{STUDIO_CHARACTER_SVG}</div>'
        f'{sticker_pipe}{sticker_voice}{sticker_eval}'
        f'</div>'
    )

    # Headline & tagline centered underneath Pip
    render_html(
        f'<div class="cv-press-stage">'
        f'<div class="cv-char-pill">'
        f'<span style="width:6px;height:6px;border-radius:50%;background:{p["accent"]};display:inline-block;"></span>'
        f'<span class="cv-char-pill-text">Meet Pip — click any floating icon around me to open a studio</span>'
        f'</div>'
        f'<h1 class="cv-press-headline">Think deeper, create louder.</h1>'
        f'{WAVY_UNDERLINE_SVG}'
        f'<p class="cv-press-copy">'
        f'One warm creative studio uniting live research, image understanding, natural voice, and a 6-stage editorial pipeline.'
        f'</p>'
        f'<div class="cv-paper-dots">'
        f'<span class="cv-paper-dot" style="background:{p["accent"]};"></span>'
        f'<span class="cv-paper-dot" style="background:{p["accent_2"]};"></span>'
        f'<span class="cv-paper-dot" style="background:{p["gold"]};"></span>'
        f'</div>'
        f'</div>'
    )

    # Open hairline typographic KPI strip (directly below dark rule — zero boxy stripes!)
    partial_n = metrics.get("partial_only_executions", metrics["partial_executions"])
    max_iter_n = metrics.get("max_iterations_executions", 0)
    task_types = metrics.get("task_type_breakdown", {})
    tt_summary = " · ".join(f"{k.replace('_', ' ').title()} {v}" for k, v in sorted(task_types.items())) or "No runs yet"
    if latest_real is not None:
        rt, rp, rf, rrate = _recompute_eval_counts(latest_real)
        eval_val = f"{rrate:.1f}%"
        eval_sub = f"Live · {rp}/{rt} passed"
    else:
        eval_val = "—"
        eval_sub = "No live eval yet"

    render_html(
        f'<div class="cv-rule-kpis">'
        f'<div class="cv-rule-kpi">'
        f'<div class="cv-rule-val" style="color:{p["accent"]};">{metrics["total_executions"]}</div>'
        f'<div class="cv-rule-label">total generations</div>'
        f'<div class="cv-rule-sub">{partial_n} partial · {max_iter_n} max-iter · {metrics["failed_executions"]} failed</div>'
        f'</div>'
        f'<div class="cv-rule-kpi">'
        f'<div class="cv-rule-val" style="color:{p["accent_2"]};">{metrics["successful_executions"]}</div>'
        f'<div class="cv-rule-label">successful runs</div>'
        f'<div class="cv-rule-sub">{tt_summary}</div>'
        f'</div>'
        f'<div class="cv-rule-kpi">'
        f'<div class="cv-rule-val" style="color:{p["gold"]};">{metrics["total_tool_calls"]}</div>'
        f'<div class="cv-rule-label">AI tool calls</div>'
        f'<div class="cv-rule-sub">{metrics["successful_tool_calls"]} succeeded · {metrics["failed_tool_calls"]} failed</div>'
        f'</div>'
        f'<div class="cv-rule-kpi">'
        f'<div class="cv-rule-val" style="color:{p["text"]};">{eval_val}</div>'
        f'<div class="cv-rule-label">evaluation score</div>'
        f'<div class="cv-rule-sub">{eval_sub}</div>'
        f'</div>'
        f'</div>'
    )

    # Clean Quick Command Bar
    with st.container(border=True):
        quick_prompt = st.text_input(
            "Quick command",
            label_visibility="collapsed",
            key="ov_quick_command",
            placeholder="Ask the research agent or enter a topic for the 6-stage Content Pipeline…",
        )
        a1, a2, a3, a4 = st.columns(4)
        with a1:
            if st.button("Ask Agent", type="primary", width="stretch", key="ov_cmd_agent"):
                if quick_prompt and quick_prompt.strip():
                    st.session_state["workspace_prompt"] = quick_prompt.strip()
                if on_navigate:
                    on_navigate("AI Chat Workspace")
        with a2:
            if st.button("Draft Content", width="stretch", key="ov_cmd_pipe"):
                if quick_prompt and quick_prompt.strip():
                    st.session_state["pipe_topic"] = quick_prompt.strip()
                if on_navigate:
                    on_navigate("Content Pipeline")
        with a3:
            if st.button("Analyze Image", width="stretch", key="ov_cmd_vision"):
                if on_navigate:
                    on_navigate("Vision Studio")
        with a4:
            if st.button("Voice Studio", width="stretch", key="ov_cmd_voice"):
                if on_navigate:
                    on_navigate("Voice Studio")

    # Studio Cards
    render_section_header("Explore the Studios", "Select any capability")
    studios = [
        ("AI Chat Workspace", "Autonomous LangGraph agent with web search & safe AST calculator.", "chat", "01", "Open Workspace →"),
        ("Vision Studio", "Upload images, extract text, explain charts & ask follow-ups.", "vision", "02", "Open Vision →"),
        ("Voice Studio", "Record speech, edit transcripts, invoke the agent & listen via TTS.", "voice", "03", "Open Voice →"),
        ("Content Pipeline", "6-stage workflow from web-grounded analysis to publish-ready piece.", "pipeline", "04", "Open Pipeline →"),
    ]
    s_cols = st.columns(4)
    for col, (title, desc, ic, idx_tag, btn_label) in zip(s_cols, studios):
        with col:
            render_studio_card(title=title, description=desc, icon_name=ic, tag=idx_tag)
            if on_navigate and st.button(btn_label, key=f"ov_nav_{ic}", width="stretch"):
                on_navigate(title)

    # Recent Activity + Tool Usage
    left, right = st.columns([1.48, 1.0])
    with left:
        render_section_header("Recent Activity", f"{metrics['total_executions']} traced executions")
        recent = metrics["recent_executions"]
        if not recent:
            render_empty_state(
                "No activity yet",
                "Run an agent task, analyze an image, transcribe voice, or draft content to populate your ledger.",
                icon_name="history",
            )
        else:
            df_recent = pd.DataFrame(
                [
                    {
                        "ID": ex["execution_id"],
                        "Studio": ex.get("task_type", "agent").replace("_", " ").title(),
                        "Mode": ex["mode"].upper(),
                        "Status": ex["final_status"].upper(),
                        "Tools": ", ".join(ex["tools_used"]) or "none",
                        "Duration (ms)": f"{ex['duration_ms']:.0f}" if ex.get("duration_ms") is not None else "—",
                        "Task": (ex["user_task"][:44] + "…") if len(ex["user_task"]) > 44 else ex["user_task"],
                    }
                    for ex in recent[:8]
                ]
            )
            st.dataframe(df_recent, hide_index=True, width="stretch", height=290)

    with right:
        render_section_header("Tool & Studio Usage", "Recorded invocations")
        breakdown = metrics["tools_breakdown"]
        if not breakdown:
            render_empty_state("Awaiting invocations", "Tool counts appear here as you use ContentVerse AI.", icon_name="evaluation")
        else:
            df_tools = pd.DataFrame(
                [{"Tool": name, "Calls": count} for name, count in breakdown.items()]
            ).sort_values("Calls", ascending=False)
            max_calls = int(df_tools["Calls"].max()) if not df_tools.empty else 1
            fig = px.bar(
                df_tools,
                x="Tool",
                y="Calls",
                color="Tool",
                color_discrete_sequence=[p["accent"], p["accent_2"], p["gold"], "#64748B", "#4DB3A4"],
                text="Calls",
            )
            fig.update_traces(textposition="outside", marker_line_width=0, cliponaxis=False)
            fig.update_layout(showlegend=False, yaxis_range=[0, max(5, max_calls * 1.25)])
            style_plotly_figure(fig, height=290)
            st.plotly_chart(fig, width="stretch")

    # Benchmark Snapshot & Live Health
    eval_col, health_col = st.columns([1.48, 1.0])
    with eval_col:
        render_section_header("Benchmark Snapshot", "Live vs mock strictly separated")
        if not latest_real and not latest_mock:
            st.info("No saved evaluation runs yet. Open **Evaluation Center** to run the 12-case benchmark.")
        else:
            if latest_real:
                rt, rp, rf, rrate = _recompute_eval_counts(latest_real)
                render_html(
                    f'<div class="cv-eval-line">'
                    f'{status_pill_html("success", "LIVE INTEGRATION")}'
                    f'<span>Run <code>{latest_real.run_id}</code> · <strong>{rp}/{rt}</strong> passed · <strong>{rrate:.2f}%</strong> · <code>{latest_real.model_name}</code></span>'
                    f'</div>'
                )
            if latest_mock:
                mt, mp, mf, mrate = _recompute_eval_counts(latest_mock)
                render_html(
                    f'<div class="cv-eval-line">'
                    f'{status_pill_html("neutral", "MOCK SUITE")}'
                    f'<span>Run <code>{latest_mock.run_id}</code> · <strong>{mp}/{mt}</strong> passed · <strong>{mrate:.2f}%</strong> · offline</span>'
                    f'</div>'
                )

    with health_col:
        render_section_header("System Health", "Connectivity check")
        g_pill = status_pill_html("ready", "CONFIGURED") if gemini_ready else status_pill_html("missing", "MISSING")
        render_html(
            f'<div class="cv-card" style="margin-bottom:0.55rem;">'
            f'<div class="cv-status-row"><span>Gemini API Key</span>{g_pill}</div>'
            f'<div class="cv-status-row"><span>Key Source</span><strong>{settings.api_key_source}</strong></div>'
            f'<div class="cv-status-row"><span>Search Engine</span><strong>{settings.search_provider.upper()}</strong></div>'
            f'<div class="cv-status-row"><span>Max Iterations</span><strong>{settings.agent_max_iterations}</strong></div>'
            f'</div>'
        )
        if st.button("Verify Live Gemini Connection", key="ov_ping_gemini", width="stretch"):
            with st.spinner(f"Pinging {settings.gemini_model}…"):
                ok, msg = verify_gemini_connectivity(settings)
            if ok:
                st.success(msg)
            else:
                st.error(msg)
