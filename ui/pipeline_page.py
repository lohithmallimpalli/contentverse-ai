"""Automated 6-stage Content Pipeline page (Aurora newsroom press)."""

from __future__ import annotations

import re
from datetime import datetime

import streamlit as st

from config.settings import Settings
from services.content_pipeline import (
    CONTENT_TYPES,
    LENGTH_PRESETS,
    WRITING_TONES,
    ContentPipelineRequest,
    ContentPipelineResult,
    PipelineStageRecord,
    build_initial_stage_records,
    run_content_pipeline,
)
from ui.components import (
    render_empty_state,
    render_html,
    render_pipeline_tracker,
    render_section_header,
    render_source_cards,
    status_pill_html,
)


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", (text or "content").strip().lower()).strip("_")
    return cleaned[:42] or "content"


def _stages_to_tracker_dicts(stages: list[PipelineStageRecord]) -> list[dict[str, object]]:
    return [
        {
            "number": s.number,
            "title": s.title,
            "status": s.status,
            "detail": s.detail,
        }
        for s in stages
    ]


def render_content_pipeline(settings: Settings, gemini_ready: bool) -> None:
    """Render the automated 6-stage ContentVerse editorial pipeline."""
    if not gemini_ready:
        st.warning(
            "**Gemini API key not configured.** Add `GEMINI_API_KEY` in `.env` or Streamlit Cloud Secrets "
            "to run the live 6-stage content pipeline."
        )

    with st.container(border=True):
        render_section_header("Editorial Brief", f"Model: {settings.gemini_content_model}")
        topic = st.text_input(
            "Topic or core idea",
            key="pipe_topic",
            placeholder="e.g., How small teams can adopt multimodal AI workflows responsibly in 2026",
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            content_type = st.selectbox("Content Type", CONTENT_TYPES, index=0, key="pipe_type")
        with c2:
            writing_tone = st.selectbox("Writing Tone", WRITING_TONES, index=0, key="pipe_tone")
        with c3:
            target_length = st.selectbox("Target Length", list(LENGTH_PRESETS.keys()), index=1, key="pipe_len")

        c4, c5 = st.columns([1.2, 1.2])
        with c4:
            target_audience = st.text_input(
                "Target Audience",
                value="Startup founders, developers, and product builders",
                key="pipe_audience",
            )
        with c5:
            keywords = st.text_input(
                "Optional Keywords (comma-separated)",
                placeholder="e.g., multimodal AI, workflow automation, evaluation",
                key="pipe_keywords",
            )

        opt_col, btn_col = st.columns([1.6, 1.0])
        with opt_col:
            use_web = st.checkbox(
                "Ground Stage 1 with AgentPilot live web search tool",
                value=True,
                key="pipe_use_web",
                help="Calls the existing web_search tool (DuckDuckGo/Tavily) before analysis so facts stay current.",
            )
        with btn_col:
            run_clicked = st.button(
                "Run 6-Stage Pipeline",
                type="primary",
                width="stretch",
                disabled=not gemini_ready,
                key="pipe_run_btn",
            )

    tracker_slot = st.empty()
    status_slot = st.empty()

    last_result: ContentPipelineResult | None = st.session_state.get("pipe_last_result")
    initial_stages = last_result.stages if last_result is not None else build_initial_stage_records()
    tracker_slot.markdown(render_pipeline_tracker(_stages_to_tracker_dicts(initial_stages)), unsafe_allow_html=True)

    def _execute_pipeline(req: ContentPipelineRequest) -> None:
        progress_bar = st.progress(0, text="Starting 6-stage pipeline…")

        def _on_update(stages: list[PipelineStageRecord], message: str) -> None:
            tracker_slot.markdown(render_pipeline_tracker(_stages_to_tracker_dicts(stages)), unsafe_allow_html=True)
            completed = sum(1 for s in stages if s.status == "completed")
            progress_bar.progress(int((completed / 6) * 100), text=message)
            status_slot.caption(message)

        res = run_content_pipeline(
            req,
            settings=settings,
            on_stage_update=_on_update,
            log_traces=True,
        )
        progress_bar.progress(100 if res.ok else 0, text="Completed." if res.ok else "Stopped with error.")
        st.session_state["pipe_last_result"] = res
        if res.ok:
            history: list[dict[str, object]] = st.session_state.setdefault("pipe_history", [])
            history.insert(
                0,
                {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "execution_id": res.execution_id,
                    "topic": req.topic,
                    "content_type": req.content_type,
                    "tone": req.writing_tone,
                    "duration_s": round(res.total_duration_ms / 1000, 1),
                    "content": res.final_content,
                },
            )
            st.session_state["pipe_history"] = history[:20]
        st.rerun()

    if run_clicked:
        if not topic or not topic.strip():
            st.error("Please enter a topic before running the content pipeline.")
        else:
            req = ContentPipelineRequest(
                topic=topic.strip(),
                content_type=content_type,
                target_audience=target_audience.strip(),
                writing_tone=writing_tone,
                target_length=target_length,
                keywords=keywords.strip(),
                use_web_research=use_web,
            )
            _execute_pipeline(req)

    if last_result is None:
        render_empty_state(
            "Your editorial press is ready",
            "Enter a topic above and launch the 6-stage pipeline. Every stage invokes Gemini in real time — from web-grounded analysis through copy editing and final publication.",
            icon_name="pipeline",
        )
        return

    if not last_result.ok:
        st.error(last_result.error_message or "Pipeline execution failed.")
        return

    # Publication Output
    st.markdown("")
    render_section_header(
        "Final Polished Content",
        f"{last_result.execution_id} · {last_result.total_duration_ms / 1000:.1f}s · {last_result.request.content_type}",
    )
    render_html(
        f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.65rem;">'
        f'{status_pill_html("success", "6/6 STAGES COMPLETE")}'
        f'{status_pill_html("ink", last_result.request.writing_tone.upper())}'
        f'{status_pill_html("neutral", last_result.request.target_length)}'
        f'</div>'
    )

    tab_final, tab_copy, tab_stages, tab_sources = st.tabs(
        ["Published Preview", "Copy Raw Markdown", "Inspect All 6 Stages", f"Sources ({len(last_result.sources)})"]
    )

    with tab_final:
        with st.container(border=True):
            st.markdown(last_result.final_content)

    with tab_copy:
        st.caption("Use the copy button in the top-right corner of the code block below:")
        st.code(last_result.final_content, language="markdown")

    with tab_stages:
        for stg in last_result.stages:
            with st.expander(f"Stage 0{stg.number} · {stg.title} ({stg.duration_ms / 1000:.1f}s)", expanded=False):
                st.markdown(stg.output or "_No output recorded._")

    with tab_sources:
        render_source_cards(last_result.sources)

    # Action bar
    slug = _slugify(last_result.request.topic)
    a1, a2, a3 = st.columns(3)
    with a1:
        if st.button("Regenerate Content", key="pipe_regen_btn", width="stretch", disabled=not gemini_ready):
            _execute_pipeline(last_result.request)
    with a2:
        st.download_button(
            "Download as Markdown (.md)",
            data=last_result.final_content.encode("utf-8"),
            file_name=f"contentverse_{slug}.md",
            mime="text/markdown",
            width="stretch",
        )
    with a3:
        st.download_button(
            "Download as Text (.txt)",
            data=last_result.final_content.encode("utf-8"),
            file_name=f"contentverse_{slug}.txt",
            mime="text/plain",
            width="stretch",
        )

    # Session Generation History
    gen_history: list[dict[str, object]] = st.session_state.get("pipe_history", [])
    if len(gen_history) > 1:
        st.markdown("")
        render_section_header("Session Generation History", f"{len(gen_history)} item(s)")
        for idx, item in enumerate(gen_history):
            with st.expander(
                f"{item['timestamp']} · {item['content_type']} · {str(item['topic'])[:60]} ({item['duration_s']}s)",
                expanded=False,
            ):
                st.markdown(str(item["content"]))
                st.download_button(
                    "Download (.md)",
                    data=str(item["content"]).encode("utf-8"),
                    file_name=f"contentverse_{slug}_{idx}.md",
                    mime="text/markdown",
                    key=f"pipe_hist_dl_{idx}",
                )
