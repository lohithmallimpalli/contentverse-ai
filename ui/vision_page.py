"""Vision Studio page — creative multimodal image analysis workspace."""

from __future__ import annotations

import hashlib

import streamlit as st

from config.settings import Settings
from services.vision_service import (
    VISION_PRESETS,
    analyze_image,
    validate_and_prepare_image,
)
from ui.components import (
    render_empty_state,
    render_html,
    render_section_header,
    status_pill_html,
)


def render_vision_studio(settings: Settings, gemini_ready: bool) -> None:
    """Render the real Gemini-powered Vision Studio page."""
    if not gemini_ready:
        st.warning(
            "**Gemini API key not configured.** Add `GEMINI_API_KEY` in `.env` or Streamlit Cloud Secrets "
            "to analyze images with a real vision-capable Gemini model."
        )

    left_col, right_col = st.columns([1.05, 1.25], gap="large")

    with left_col:
        render_section_header(
            "Image Lightbox",
            f"Model: {settings.gemini_vision_model}",
        )
        uploaded = st.file_uploader(
            "Upload an image (PNG, JPG, JPEG, WEBP — max 12 MB)",
            type=["png", "jpg", "jpeg", "webp"],
            key="vision_uploader",
        )

        if uploaded is not None:
            raw_bytes = uploaded.getvalue()
            file_sig = hashlib.sha256(raw_bytes).hexdigest()[:16]
            if st.session_state.get("vision_image_sig") != file_sig:
                validated, err = validate_and_prepare_image(raw_bytes, uploaded.name)
                if err or validated is None:
                    st.session_state["vision_validated"] = None
                    st.session_state["vision_image_sig"] = None
                    st.session_state["vision_history"] = []
                    st.error(err or "Could not validate image.")
                else:
                    st.session_state["vision_validated"] = validated
                    st.session_state["vision_image_sig"] = file_sig
                    st.session_state["vision_history"] = []

        validated = st.session_state.get("vision_validated")
        if validated is not None:
            st.image(validated.encoded_bytes, caption=validated.filename, width="stretch")
            size_kb = validated.original_bytes_len / 1024.0
            render_html(
                f'<div class="cv-lightbox">'
                f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.4rem;">'
                f'{status_pill_html("success", validated.format_name)}'
                f'{status_pill_html("neutral", f"{validated.width} × {validated.height} px")}'
                f'{status_pill_html("neutral", f"{size_kb:.1f} KB")}'
                f'</div>'
                f'</div>'
            )
            c_clear, c_reset = st.columns(2)
            with c_clear:
                if st.button("Clear Conversation", key="vision_clear_chat", width="stretch"):
                    st.session_state["vision_history"] = []
                    st.rerun()
            with c_reset:
                if st.button("Reset Studio", key="vision_reset_all", width="stretch"):
                    st.session_state["vision_validated"] = None
                    st.session_state["vision_image_sig"] = None
                    st.session_state["vision_history"] = []
                    st.session_state["vision_prompt_input"] = ""
                    st.rerun()
        else:
            render_empty_state(
                "Drop an image onto the lightbox",
                "Upload charts, diagrams, screenshots, documents, or photos in PNG, JPG, JPEG, or WEBP format to run real Gemini multimodal analysis.",
                icon_name="vision",
            )

    with right_col:
        render_section_header("Visual Analysis Console", "Preset actions & follow-up Q&A")
        preset_cols = st.columns(2)
        preset_items = list(VISION_PRESETS.items())
        for idx, (label, prompt_text) in enumerate(preset_items):
            with preset_cols[idx % 2]:
                if st.button(label, key=f"vision_preset_{idx}", width="stretch"):
                    st.session_state["vision_prompt_input"] = prompt_text

        question = st.text_area(
            "Ask a question about the image",
            key="vision_prompt_input",
            height=110,
            placeholder="Example: Explain this machine learning chart in simple English, highlighting key trends and metrics.",
        )

        history: list[dict[str, str]] = st.session_state.setdefault("vision_history", [])
        btn_label = "Ask Follow-Up" if history else "Analyze Image"
        analyze_clicked = st.button(
            btn_label,
            type="primary",
            width="stretch",
            disabled=not gemini_ready or validated is None,
            key="vision_analyze_btn",
        )

        if analyze_clicked:
            if validated is None:
                st.error("Please upload a valid image first.")
            elif not question or not question.strip():
                st.error("Please enter a question or pick one of the analysis presets.")
            else:
                with st.spinner(f"Analyzing image with {settings.gemini_vision_model}…"):
                    result = analyze_image(
                        validated,
                        question.strip(),
                        conversation_history=history,
                        settings=settings,
                        log_traces=True,
                    )
                if result.ok:
                    history.append(
                        {
                            "question": result.prompt,
                            "answer": result.answer,
                            "duration_ms": f"{result.duration_ms:.0f}",
                            "execution_id": result.execution_id,
                            "model": result.model_name,
                        }
                    )
                    st.session_state["vision_history"] = history
                    st.rerun()
                else:
                    st.error(result.error_message or "Image analysis failed.")

        st.markdown("")
        render_section_header(
            "Analysis Thread",
            f"{len(history)} turn(s)" if history else "No turns yet",
        )
        if not history:
            render_empty_state(
                "Ready to inspect",
                "Select a quick preset or type your own question above. Follow-up questions stay grounded in the uploaded image.",
                icon_name="sparkles",
            )
        else:
            for idx, turn in enumerate(reversed(history)):
                turn_num = len(history) - idx
                with st.container(border=True):
                    render_html(
                        f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.4rem;margin-bottom:0.45rem;">'
                        f'{status_pill_html("ink", f"TURN {turn_num}")}'
                        f'<span style="font-family:var(--cv-mono);font-size:0.7rem;color:var(--cv-muted);">'
                        f'{turn.get("duration_ms", "—")} ms · {turn.get("execution_id", "")}'
                        f'</span>'
                        f'</div>'
                    )
                    st.markdown(f"**Prompt:** {turn['question']}")
                    st.markdown("---")
                    st.markdown(turn["answer"])
