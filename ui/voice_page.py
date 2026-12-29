"""Voice Studio page — acoustic soundboard with live STT, Agent integration, and TTS."""

from __future__ import annotations

import hashlib
from typing import Any

import streamlit as st

from agent import run_agent
from config.settings import Settings
from core.schemas import ExecutionStatus
from services.voice_service import (
    TTS_LANGUAGES,
    synthesize_speech,
    transcribe_audio,
)
from ui.components import (
    render_empty_state,
    render_execution_timeline,
    render_html,
    render_section_header,
    render_source_cards,
    render_waveform,
    status_pill_html,
)


def render_voice_studio(settings: Settings, gemini_ready: bool) -> None:
    """Render the real cloud-compatible Voice Studio workspace."""
    # Apply any deferred updates BEFORE widgets with these keys are instantiated
    if "pending_voice_tts_text" in st.session_state:
        st.session_state["voice_tts_text"] = st.session_state.pop("pending_voice_tts_text")
    if "pending_voice_transcript" in st.session_state:
        st.session_state["voice_transcript"] = st.session_state.pop("pending_voice_transcript")

    if not gemini_ready:
        st.warning(
            "**Gemini API key not configured.** Speech-to-Text transcription and AI agent responses "
            "require `GEMINI_API_KEY` in `.env` or Streamlit Cloud Secrets. Text-to-Speech (gTTS) works independently."
        )

    # Dynamic waveform driven by real session state
    wave_state = st.session_state.get("voice_wave_state", "idle")
    wave_caption = st.session_state.get("voice_wave_caption", "")

    left_col, right_col = st.columns([1.05, 1.2], gap="large")

    with left_col:
        render_section_header("Speech-to-Text Booth", f"Model: {settings.gemini_audio_model}")
        render_waveform(state=wave_state, caption=wave_caption)

        audio_input = st.audio_input(
            "Record your voice message",
            key="voice_mic_recorder",
            help="Allow microphone access in your browser. Works over HTTPS on Streamlit Community Cloud.",
        )

        with st.expander("Or upload an audio file (WAV, MP3, OGG, WEBM, M4A, FLAC)"):
            uploaded_audio = st.file_uploader(
                "Upload audio clip",
                type=["wav", "mp3", "ogg", "webm", "m4a", "flac"],
                key="voice_file_uploader",
            )

        active_bytes: bytes | None = None
        active_name = "recording.wav"
        active_mime: str | None = None
        if audio_input is not None:
            active_bytes = audio_input.getvalue()
            active_name = getattr(audio_input, "name", None) or "recording.wav"
            active_mime = getattr(audio_input, "type", None) or "audio/wav"
        elif uploaded_audio is not None:
            active_bytes = uploaded_audio.getvalue()
            active_name = uploaded_audio.name
            active_mime = uploaded_audio.type

        if active_bytes is not None:
            audio_sig = hashlib.sha256(active_bytes).hexdigest()[:16]
            if st.session_state.get("voice_last_audio_sig") != audio_sig:
                st.session_state["voice_last_audio_sig"] = audio_sig
                st.session_state["voice_wave_state"] = "recording"
                st.session_state["voice_wave_caption"] = f"AUDIO CAPTURED · {len(active_bytes)/1024:.1f} KB"

        st.caption(
            "Tip: If your browser blocks the microphone, click the lock icon next to the URL bar "
            "to grant microphone permission, or upload a recorded clip above."
        )

        c_tr, c_clr = st.columns([1.4, 1.0])
        with c_tr:
            transcribe_clicked = st.button(
                "Transcribe Audio",
                type="primary",
                width="stretch",
                disabled=not gemini_ready or active_bytes is None,
                key="voice_transcribe_btn",
            )
        with c_clr:
            if st.button("Reset Audio", key="voice_reset_btn", width="stretch"):
                st.session_state["voice_wave_state"] = "idle"
                st.session_state["voice_wave_caption"] = ""
                st.session_state["voice_last_audio_sig"] = None
                st.session_state["pending_voice_transcript"] = ""
                st.session_state["pending_voice_tts_text"] = ""
                st.session_state["voice_tts_bytes"] = None
                st.session_state["voice_agent_result"] = None
                st.rerun()

        if transcribe_clicked and active_bytes is not None:
            st.session_state["voice_wave_state"] = "transcribing"
            with st.spinner(f"Transcribing audio with {settings.gemini_audio_model}…"):
                tr = transcribe_audio(
                    active_bytes,
                    filename=active_name,
                    reported_mime=active_mime,
                    settings=settings,
                    log_traces=True,
                )
            if tr.ok:
                st.session_state["pending_voice_transcript"] = tr.text
                st.session_state["voice_wave_state"] = "ready"
                st.session_state["voice_wave_caption"] = f"TRANSCRIBED IN {tr.duration_ms:.0f} MS"
                st.success(f"Transcription complete ({tr.duration_ms:.0f} ms).")
                st.rerun()
            else:
                st.session_state["voice_wave_state"] = "idle"
                st.session_state["voice_wave_caption"] = "TRANSCRIPTION ERROR"
                st.error(tr.error_message or "Could not transcribe audio.")

        # Text-to-Speech standalone / agent reply player
        st.markdown("")
        render_section_header("Text-to-Speech Studio", "Cloud-ready gTTS MP3")
        lang_label = st.selectbox("Voice Accent / Language", list(TTS_LANGUAGES.keys()), index=0, key="voice_tts_lang")
        slow_mode = st.checkbox("Slower, clearer narration", value=False, key="voice_tts_slow")
        custom_tts = st.text_area(
            "Text to speak (auto-filled when the AI agent responds)",
            key="voice_tts_text",
            height=90,
            placeholder="Paste any text or generate an AI response to listen aloud…",
        )
        t_col1, t_col2 = st.columns([1.4, 1.0])
        with t_col1:
            speak_clicked = st.button("Generate Spoken Audio", key="voice_tts_btn", width="stretch")
        with t_col2:
            if st.button("Stop / Clear Audio", key="voice_tts_clear", width="stretch"):
                st.session_state["voice_tts_bytes"] = None
                st.session_state["voice_wave_state"] = "idle"
                st.session_state["voice_wave_caption"] = "AUDIO CLEARED"
                st.rerun()

        if speak_clicked:
            if not custom_tts or not custom_tts.strip():
                st.error("Enter or generate text before synthesizing speech.")
            else:
                st.session_state["voice_wave_state"] = "synthesizing"
                with st.spinner("Synthesizing MP3 audio…"):
                    tts_res = synthesize_speech(
                        custom_tts.strip(),
                        lang_code=TTS_LANGUAGES[lang_label],
                        slow=slow_mode,
                        settings=settings,
                        log_traces=True,
                    )
                if tts_res.ok:
                    st.session_state["voice_tts_bytes"] = tts_res.audio_bytes
                    st.session_state["voice_wave_state"] = "playing"
                    st.session_state["voice_wave_caption"] = f"MP3 READY · {tts_res.char_count} CHARS"
                    st.rerun()
                else:
                    st.session_state["voice_wave_state"] = "idle"
                    st.error(tts_res.error_message or "Speech synthesis failed.")

        tts_bytes: bytes | None = st.session_state.get("voice_tts_bytes")
        if tts_bytes:
            st.audio(tts_bytes, format="audio/mp3")
            st.download_button(
                "Download MP3 Audio",
                data=tts_bytes,
                file_name="contentverse_voice_response.mp3",
                mime="audio/mp3",
                width="stretch",
            )

    with right_col:
        render_section_header("Transcript & Agent Bridge", "Edit before sending to AgentPilot AI")
        transcript_text = st.text_area(
            "Editable transcription",
            key="voice_transcript",
            height=135,
            placeholder="Your transcribed speech appears here. You can edit it or type a request directly, then send it to the AI agent.",
        )
        auto_speak = st.checkbox("Auto-generate spoken audio for the AI response", value=True, key="voice_auto_tts")

        send_clicked = st.button(
            "Send to AI Agent",
            type="primary",
            width="stretch",
            disabled=not gemini_ready,
            key="voice_send_agent_btn",
        )

        if send_clicked:
            if not transcript_text or not transcript_text.strip():
                st.error("Please record/transcribe audio or type a prompt first.")
            else:
                progress = st.status("Running AgentPilot AI on your voice prompt…", expanded=True)

                def _on_ev(event: dict[str, Any]) -> None:
                    progress.write(f"• {event.get('label') or event.get('phase')}")

                result = run_agent(
                    transcript_text.strip(),
                    settings=settings,
                    log_traces=True,
                    on_event=_on_ev,
                )
                st.session_state["voice_agent_result"] = result
                st.session_state["pending_voice_tts_text"] = result.final_answer
                progress.update(
                    label=f"Agent finished ({result.status.value.upper()}) in {result.duration_ms:.0f} ms",
                    state="complete" if result.status != ExecutionStatus.ERROR else "error",
                    expanded=False,
                )
                if auto_speak and result.status != ExecutionStatus.ERROR and result.final_answer:
                    with st.spinner("Generating spoken reply…"):
                        tts_res = synthesize_speech(
                            result.final_answer,
                            lang_code=TTS_LANGUAGES[lang_label],
                            slow=slow_mode,
                            settings=settings,
                            log_traces=True,
                        )
                    if tts_res.ok:
                        st.session_state["voice_tts_bytes"] = tts_res.audio_bytes
                        st.session_state["voice_wave_state"] = "playing"
                        st.session_state["voice_wave_caption"] = "AI REPLY READY · PRESS PLAY"
                st.rerun()

        result = st.session_state.get("voice_agent_result")
        if result is None:
            render_empty_state(
                "Connected to your live AI agent",
                "Voice prompts run through the full AgentPilot LangGraph workflow — with real web search and calculator tools — and can be read aloud automatically.",
                icon_name="voice",
            )
        else:
            render_html(
                f'<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;margin:0.4rem 0 0.65rem 0;">'
                f'{status_pill_html(result.status.value, result.status.value.upper())}'
                f'{status_pill_html("neutral", f"{len(result.tool_calls)} TOOL CALL(S)")}'
                f'<span style="font-family:var(--cv-mono);font-size:0.72rem;color:var(--cv-muted);">{result.duration_ms:.0f} ms · {result.execution_id}</span>'
                f'</div>'
            )
            with st.container(border=True):
                if result.status == ExecutionStatus.ERROR:
                    st.error(result.final_answer)
                else:
                    st.markdown(result.final_answer)
            if result.sources:
                render_section_header("Sources", f"{len(result.sources)} URL(s)")
                render_source_cards(result.sources)
            if result.tool_calls:
                render_execution_timeline(
                    result.tool_calls,
                    iterations=result.iterations,
                    max_iterations=settings.agent_max_iterations,
                )
