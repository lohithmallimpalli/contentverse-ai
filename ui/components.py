"""Reusable dual-theme (Light & Dark) UI components for ContentVerse AI."""

from __future__ import annotations

import html
import json
import re
from typing import Any

import plotly.graph_objects as go
import streamlit as st

from core.schemas import ToolTraceEvent
from ui.icons import LOGO_SVG, icon
from ui.theme import get_theme_palette


def _compact_html(markup: str) -> str:
    """Strip leading indentation and blank lines so CommonMark never escapes HTML."""
    lines = [line.strip() for line in markup.splitlines() if line.strip()]
    joined = "".join(lines)
    return re.sub(r">\s+<", "><", joined)


def render_html(markup: str) -> None:
    """Safely render compact HTML inside Streamlit."""
    st.markdown(_compact_html(markup), unsafe_allow_html=True)


def status_pill_html(status: str, label: str | None = None) -> str:
    """Return compact HTML markup for a clean status pill."""
    raw = (status or "").strip().lower()
    display = html.escape(label or status.upper())

    if raw in {"success", "pass", "passed", "ready", "connected", "available", "completed", "live", "active", "integration"}:
        cls = "cv-pill-success"
    elif raw in {"error", "fail", "failed", "missing", "unavailable"}:
        cls = "cv-pill-error"
    elif raw in {"partial", "max_iterations", "warning", "configured", "running", "mock", "recording"}:
        cls = "cv-pill-warning"
    elif raw in {"ink", "studio"}:
        cls = "cv-pill-ink"
    else:
        cls = "cv-pill-neutral"

    return f'<span class="cv-pill {cls}"><span class="cv-pill-dot"></span>{display}</span>'


def render_sidebar_brand(tagline: str) -> None:
    """Render clickable ContentVerse AI brand mark & wordmark navigating back to Overview.

    Uses inline `<span>` elements inside `<a>` so CommonMark never splits the flex row.
    """
    short_tag = tagline if tagline and len(tagline) <= 32 else "Multimodal AI Studio"
    render_html(
        f'<a class="cv-brand" href="?page=Overview" target="_self" title="Go to Home (Overview)">'
        f'<span class="cv-brand-logo-wrap">{LOGO_SVG}</span>'
        f'<span class="cv-brand-text">'
        f'<span class="cv-brand-name">Content<span class="cv-brand-accent">Verse</span> AI</span>'
        f'<span class="cv-brand-tag">{html.escape(short_tag)}</span>'
        f'</span>'
        f'</a>'
    )


def render_sidebar_footer(
    *,
    gemini_ready: bool,
    model_name: str,
    search_provider: str,
    has_tavily: bool,
    execution_mode: str = "LIVE",
) -> None:
    """Render concise system health panel at the bottom of the sidebar."""
    conn_pill = (
        status_pill_html("ready", "ONLINE")
        if gemini_ready
        else status_pill_html("missing", "NO KEY")
    )
    search_label = search_provider + (" (key)" if search_provider == "tavily" and has_tavily else "")
    render_html(
        f'<div class="cv-sidebar-status">'
        f'<div class="cv-sidebar-status-head">'
        f'<span>System Status</span>'
        f'{status_pill_html("live" if execution_mode.upper() == "LIVE" else "mock", execution_mode.upper())}'
        f'</div>'
        f'<div class="cv-status-row"><span>Gemini API</span>{conn_pill}</div>'
        f'<div class="cv-status-row"><span>Model</span><strong>{html.escape(model_name)}</strong></div>'
        f'<div class="cv-status-row"><span>Search</span><strong>{html.escape(search_label)}</strong></div>'
        f'</div>'
    )


def render_top_header(
    *,
    title: str,
    breadcrumb: str,
    gemini_ready: bool,
    model_name: str,
    mode_label: str = "LIVE",
    icon_name: str = "overview",
    accent_color: str | None = None,
) -> None:
    """Render the clean top header bar respecting Light/Dark mode."""
    p = get_theme_palette()
    ic_color = accent_color or p["accent"]
    sys_pill = (
        status_pill_html("success", f"GEMINI · {model_name}")
        if gemini_ready
        else status_pill_html("error", "API KEY MISSING")
    )
    mode_pill = status_pill_html("ink", f"{mode_label.upper()} STUDIO")
    render_html(
        f'<div class="cv-topbar">'
        f'<div class="cv-topbar-left">'
        f'<div class="cv-topbar-icon">{icon(icon_name, size=18, color=ic_color)}</div>'
        f'<div>'
        f'<div class="cv-eyebrow">{html.escape(breadcrumb)}</div>'
        f'<div class="cv-page-title">{html.escape(title)}</div>'
        f'</div>'
        f'</div>'
        f'<div class="cv-topbar-right">{mode_pill}{sys_pill}</div>'
        f'</div>'
    )


def render_metric_card(
    label: str,
    value: str,
    subtext: str = "",
    accent: str = "teal",
    icon_name: str | None = None,
) -> None:
    """Render a clean SaaS metric card adapting automatically to Light/Dark mode."""
    p = get_theme_palette()
    accent_cls = {
        "coral": "cv-metric-amber",
        "amber": "cv-metric-amber",
        "teal": "cv-metric-accent",
        "cyan": "cv-metric-accent",
        "green": "cv-metric-accent",
        "lime": "cv-metric-accent",
        "danger": "cv-metric-danger",
        "ink": "cv-metric-neutral",
        "peach": "cv-metric-neutral",
        "neutral": "cv-metric-neutral",
        "violet": "cv-metric-neutral",
    }.get(accent, "cv-metric-accent")
    icon_color = p["accent_2"] if accent in {"coral", "amber"} else (p["danger"] if accent == "danger" else p["accent"])
    icon_html = icon(icon_name, size=15, color=icon_color) if icon_name else ""
    render_html(
        f'<div class="cv-card cv-metric-card {accent_cls}">'
        f'<div class="cv-metric-top">'
        f'<div class="cv-metric-label">{html.escape(label)}</div>'
        f'{icon_html}'
        f'</div>'
        f'<div class="cv-metric-value">{html.escape(value)}</div>'
        f'<div class="cv-metric-sub">{html.escape(subtext)}</div>'
        f'</div>'
    )


def render_studio_card(
    *,
    title: str,
    description: str,
    icon_name: str,
    tag: str,
    bg_tint: str = "",
    accent: str = "",
) -> None:
    """Render a clean architectural studio card with single docked action below."""
    p = get_theme_palette()
    render_html(
        f'<div class="cv-studio-card">'
        f'<div>'
        f'<div class="cv-studio-head">'
        f'<div class="cv-studio-icon">{icon(icon_name, size=17, color=p["accent"])}</div>'
        f'<span class="cv-studio-index">{html.escape(tag)}</span>'
        f'</div>'
        f'<div class="cv-studio-title">{html.escape(title)}</div>'
        f'<div class="cv-studio-desc">{html.escape(description)}</div>'
        f'</div>'
        f'</div>'
    )


def render_section_header(title: str, meta: str = "") -> None:
    """Render a clean section divider header."""
    meta_html = f'<span class="cv-section-meta">{html.escape(meta)}</span>' if meta else ""
    render_html(
        f'<div class="cv-section-head">'
        f'<span class="cv-section-title">{html.escape(title)}</span>'
        f'{meta_html}'
        f'</div>'
    )


def render_empty_state(title: str, description: str, icon_name: str = "sparkles") -> None:
    """Render a clean theme-aware empty state with vector icon."""
    p = get_theme_palette()
    render_html(
        f'<div class="cv-empty-state">'
        f'<div class="cv-empty-icon-wrap">'
        f'{icon(icon_name, size=21, color=p["accent"])}'
        f'</div>'
        f'<div class="cv-empty-title">{html.escape(title)}</div>'
        f'<div class="cv-empty-desc">{html.escape(description)}</div>'
        f'</div>'
    )


def render_waveform(state: str = "idle", caption: str = "") -> None:
    """Render a dynamic waveform visualizer reflecting the REAL Voice Studio state."""
    valid_states = {"idle", "recording", "transcribing", "synthesizing", "playing", "ready"}
    safe_state = state if state in valid_states else "idle"
    delays = [0.0, 0.12, 0.25, 0.08, 0.32, 0.18, 0.42, 0.1, 0.28, 0.05, 0.36, 0.15, 0.22, 0.09, 0.3, 0.14, 0.26, 0.06]
    bars = "".join(
        f'<span class="cv-wave-bar" style="animation-delay:{d:.2f}s;"></span>'
        for d in delays
    )
    default_caption = {
        "idle": "READY FOR AUDIO INPUT",
        "recording": "CAPTURING MICROPHONE AUDIO",
        "transcribing": "TRANSCRIBING WITH GEMINI",
        "synthesizing": "GENERATING SPOKEN AUDIO",
        "playing": "AUDIO READY · PRESS PLAY",
        "ready": "TRANSCRIPT READY",
    }[safe_state]
    text = html.escape(caption or default_caption)
    render_html(
        f'<div class="cv-waveform-stage cv-wave-{safe_state}">'
        f'{icon("wave", size=18, color="#E5B44B")}'
        f'<div class="cv-wave-bars">{bars}</div>'
        f'<div class="cv-wave-caption">{text}</div>'
        f'</div>'
    )


def render_pipeline_tracker(stages: list[dict[str, Any]]) -> str:
    """Return HTML markup for the 6-stage animated Content Pipeline status tracker."""
    cards: list[str] = []
    for stg in stages:
        idx = stg.get("number", 1)
        title = html.escape(str(stg.get("title", f"Stage {idx}")))
        status = str(stg.get("status", "pending")).lower()
        detail = html.escape(str(stg.get("detail", "Waiting")))
        cls = {
            "running": "cv-stage-running",
            "completed": "cv-stage-completed",
            "error": "cv-stage-error",
        }.get(status, "cv-stage-pending")
        badge = {
            "running": "LIVE",
            "completed": "DONE",
            "error": "ERR",
        }.get(status, "WAIT")
        cards.append(
            f'<div class="cv-stage {cls}">'
            f'<div class="cv-stage-top">'
            f'<span class="cv-stage-num">0{idx}</span>'
            f'<span style="font-family:var(--cv-mono);font-size:0.62rem;font-weight:600;color:var(--cv-muted);">{badge}</span>'
            f'</div>'
            f'<div class="cv-stage-title">{title}</div>'
            f'<div class="cv-stage-detail">{detail}</div>'
            f'</div>'
        )
    return _compact_html(f'<div class="cv-pipeline-track">{"".join(cards)}</div>')


def render_source_cards(sources: list[dict[str, str]]) -> None:
    """Render extracted web source URLs as clean theme-aware cards."""
    if not sources:
        st.caption("No external web sources were retrieved for this execution.")
        return
    for src in sources:
        title = html.escape(src.get("title") or src.get("url") or "Source")
        url = src.get("url") or ""
        safe_url = html.escape(url, quote=True)
        render_html(
            f'<div class="cv-source-card">'
            f'<div style="min-width:0;flex:1;">'
            f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{title}</a>'
            f'<div class="cv-source-url">{safe_url}</div>'
            f'</div>'
            f'{status_pill_html("success", "SOURCE")}'
            f'</div>'
        )


def render_execution_timeline(
    tool_calls: list[ToolTraceEvent],
    *,
    iterations: int,
    max_iterations: int,
) -> None:
    """Render step-by-step execution timeline for observable agent tool events."""
    render_section_header(
        "Execution Timeline",
        f"{len(tool_calls)} tool call(s) · {iterations}/{max_iterations} iteration(s)",
    )
    if not tool_calls:
        st.info("No tools were invoked during this execution.")
        return

    for ev in tool_calls:
        status_label = "SUCCESS" if ev.status.value == "success" else "FAILED"
        duration_str = f"{ev.duration_ms:.0f} ms" if ev.duration_ms is not None else "—"
        header = f"Step {ev.step_number}  ·  {ev.tool_name}  ·  {status_label}  ·  {duration_str}"
        with st.expander(header, expanded=(ev.status.value == "error")):
            pill = status_pill_html(status_label.lower(), status_label)
            ts = html.escape(ev.timestamp)
            reason = html.escape(ev.selection_reason)
            render_html(
                f'<div style="display:flex;align-items:center;gap:0.65rem;flex-wrap:wrap;margin-bottom:0.45rem;">'
                f'{pill}'
                f'<span style="color:var(--cv-muted);font-size:0.75rem;">Duration: <code>{duration_str}</code> · Timestamp: <code>{ts}</code></span>'
                f'</div>'
            )
            st.caption(f"Action summary: {reason}")
            c_in, c_out = st.columns([1, 1.35])
            with c_in:
                st.markdown("**Input**")
                formatted_in = (
                    json.dumps(ev.tool_input, indent=2)
                    if isinstance(ev.tool_input, dict)
                    else str(ev.tool_input)
                )
                st.code(formatted_in, language="json")
            with c_out:
                st.markdown("**Output Summary**")
                preview = ev.tool_output
                if len(preview) > 1200:
                    preview = preview[:1200] + "\n... (truncated for display)"
                st.code(preview, language="text")
            if ev.error_message:
                st.error(ev.error_message)


def style_plotly_figure(fig: go.Figure, height: int = 300) -> go.Figure:
    """Apply active Light/Dark Emerald & Slate styling to Plotly charts."""
    p = get_theme_palette()
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=p["plot_bg"],
        font=dict(family="Inter, sans-serif", color=p["text"], size=12),
        height=height,
        margin=dict(l=18, r=18, t=22, b=18),
        xaxis=dict(
            gridcolor=p["plot_grid"],
            zeroline=False,
            tickfont=dict(color=p["text_soft"], size=11),
        ),
        yaxis=dict(
            gridcolor=p["plot_grid"],
            zeroline=False,
            tickfont=dict(color=p["text_soft"], size=11),
        ),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=p["text_soft"], size=11)),
    )
    return fig
