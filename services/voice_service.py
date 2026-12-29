"""Voice Studio service — cloud-ready Speech-to-Text and Text-to-Speech.

Design choices for reliable Streamlit Community Cloud deployment:
- Speech-to-Text (STT): Sends recorded browser audio bytes (`st.audio_input`) or
  uploaded audio directly to a multimodal Google Gemini model. Requires ZERO
  local system audio binaries (`ffmpeg`, `PortAudio`, `PyAudio`).
- Text-to-Speech (TTS): Uses pure-Python `gTTS` generating in-memory MP3 bytes
  (`io.BytesIO`), avoiding OS speech engines (`espeak`/`pyttsx3`) and disk leaks.
"""

from __future__ import annotations

import base64
import io
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage

from config.settings import Settings, get_settings, redact_secrets
from core.llm import (
    LLMConfigurationError,
    check_gemini_readiness,
    check_model_modality_support,
    classify_gemini_error,
    create_gemini_llm,
    extract_response_text,
)
from core.schemas import ToolStatus, ToolTraceEvent
from tracing.logger import TraceLogger

SUPPORTED_AUDIO_MIME: dict[str, str] = {
    ".wav": "audio/wav",
    ".mp3": "audio/mp3",
    ".ogg": "audio/ogg",
    ".webm": "audio/webm",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
}

MIN_AUDIO_BYTES = 128
MAX_AUDIO_BYTES = 20 * 1024 * 1024  # 20 MB ceiling
MAX_TTS_CHARS = 3500

TTS_LANGUAGES: dict[str, str] = {
    "English (US)": "en",
    "English (UK)": "en-GB",
    "English (India)": "en-IN",
    "Hindi": "hi",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
}


@dataclass(frozen=True)
class TranscriptionResult:
    """Result from Speech-to-Text transcription."""

    execution_id: str
    ok: bool
    text: str
    model_name: str
    mime_type: str
    duration_ms: float
    error_message: str | None = None


@dataclass(frozen=True)
class SpeechSynthesisResult:
    """Result from Text-to-Speech synthesis."""

    execution_id: str
    ok: bool
    audio_bytes: bytes
    mime_type: str
    duration_ms: float
    char_count: int
    error_message: str | None = None


def detect_audio_mime_type(filename: str | None, reported_mime: str | None = None) -> tuple[str | None, str | None]:
    """Validate and normalize audio MIME type from file extension or upload metadata."""
    if reported_mime and reported_mime.strip().lower().startswith("audio/"):
        normalized = reported_mime.strip().lower().split(";")[0]
        if normalized == "audio/mpeg":
            return "audio/mp3", None
        if normalized in set(SUPPORTED_AUDIO_MIME.values()) | {"audio/x-wav", "audio/wave"}:
            return "audio/wav" if normalized in {"audio/x-wav", "audio/wave"} else normalized, None

    if filename:
        ext = Path(filename).suffix.lower()
        if ext in SUPPORTED_AUDIO_MIME:
            return SUPPORTED_AUDIO_MIME[ext], None
        return (
            None,
            f"Unsupported audio format '{ext or 'unknown'}'. Supported formats: WAV, MP3, OGG, WEBM, M4A, FLAC.",
        )
    return "audio/wav", None


def validate_audio_bytes(
    audio_bytes: bytes | None,
    filename: str | None = None,
    reported_mime: str | None = None,
) -> tuple[str | None, str | None]:
    """Validate raw audio payload before calling the transcription API."""
    if not audio_bytes:
        return None, "No audio data received. Record a message or upload an audio file first."
    if len(audio_bytes) < MIN_AUDIO_BYTES:
        return None, "The recording appears empty or too short. Please speak for at least 1 second and try again."
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        mb = len(audio_bytes) / (1024 * 1024)
        return None, f"Audio file is too large ({mb:.1f} MB). Maximum supported size is {MAX_AUDIO_BYTES // (1024 * 1024)} MB."
    return detect_audio_mime_type(filename, reported_mime)


def _strip_markdown_for_speech(text: str) -> str:
    """Convert Markdown responses into clean, natural spoken prose."""
    cleaned = text or ""
    cleaned = re.sub(r"```[\s\S]*?```", " code snippet omitted. ", cleaned)
    cleaned = re.sub(r"`([^`]*)`", r"\1", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\((https?://[^\)]+)\)", r"\1", cleaned)
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    cleaned = re.sub(r"[#*_>~|]+", " ", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def transcribe_audio(
    audio_bytes: bytes | None,
    *,
    filename: str | None = "recording.wav",
    reported_mime: str | None = None,
    settings: Settings | None = None,
    trace_logger: TraceLogger | None = None,
    llm_override: Any | None = None,
    log_traces: bool = True,
) -> TranscriptionResult:
    """Transcribe spoken audio bytes using Google Gemini multimodal audio input."""
    cfg = settings or get_settings(reload_env=True)
    model_name = cfg.gemini_audio_model or cfg.gemini_model
    execution_id = f"stt-{uuid.uuid4().hex[:10]}"
    tracer = trace_logger or TraceLogger(cfg.trace_log_path)
    t0 = time.perf_counter()

    mime_type, validation_err = validate_audio_bytes(audio_bytes, filename, reported_mime)
    if validation_err or not mime_type or not audio_bytes:
        return TranscriptionResult(
            execution_id=execution_id,
            ok=False,
            text="",
            model_name=model_name,
            mime_type=mime_type or "unknown",
            duration_ms=0.0,
            error_message=validation_err or "Invalid audio input.",
        )

    if llm_override is None:
        ready, ready_msg = check_gemini_readiness(cfg)
        if not ready:
            return TranscriptionResult(
                execution_id=execution_id,
                ok=False,
                text="",
                model_name=model_name,
                mime_type=mime_type,
                duration_ms=0.0,
                error_message=ready_msg,
            )
        compat_ok, compat_msg = check_model_modality_support(model_name, modality="audio")
        if not compat_ok:
            return TranscriptionResult(
                execution_id=execution_id,
                ok=False,
                text="",
                model_name=model_name,
                mime_type=mime_type,
                duration_ms=0.0,
                error_message=compat_msg,
            )

    prompt = (
        "Transcribe the spoken speech in this audio verbatim into plain text. "
        "Do not add commentary, labels, quotes, or timestamps. "
        "If the audio contains only silence or unintelligible noise, respond exactly with: [SILENCE]"
    )
    b64_audio = base64.b64encode(audio_bytes).decode("ascii")

    try:
        if llm_override is not None:
            msg = HumanMessage(
                content=[
                    {"type": "text", "text": prompt},
                    {"type": "media", "data": b64_audio, "mime_type": mime_type},
                ]
            )
            response = llm_override.invoke([msg])
            transcript = extract_response_text(response)
        else:
            llm = create_gemini_llm(cfg, model_override=model_name, temperature_override=0.0)
            msg = HumanMessage(
                content=[
                    {"type": "text", "text": prompt},
                    {"type": "media", "data": b64_audio, "mime_type": mime_type},
                ]
            )
            response = llm.invoke([msg])
            transcript = extract_response_text(response)

        duration_ms = round((time.perf_counter() - t0) * 1000, 2)
        if not transcript or transcript.strip().upper() == "[SILENCE]":
            return TranscriptionResult(
                execution_id=execution_id,
                ok=False,
                text="",
                model_name=model_name,
                mime_type=mime_type,
                duration_ms=duration_ms,
                error_message="No clear speech was detected in the recording. Check your microphone and try speaking closer.",
            )

        if log_traces:
            tracer.log_event(
                ToolTraceEvent(
                    execution_id=execution_id,
                    step_number=1,
                    user_task="[Voice STT] Transcribe recorded audio",
                    agent_action="speech_to_text",
                    tool_name="voice_stt",
                    tool_input={
                        "model": model_name,
                        "mime_type": mime_type,
                        "audio_bytes": len(audio_bytes),
                    },
                    tool_output=(transcript[:320] + "...") if len(transcript) > 320 else transcript,
                    selection_reason="Transcribe user audio using Gemini multimodal speech input.",
                    status=ToolStatus.SUCCESS,
                    duration_ms=duration_ms,
                    mode="live",
                    task_type="voice",
                )
            )
            tracer.log_execution_lifecycle(
                execution_id=execution_id,
                user_task="[Voice STT] Transcribe recorded audio",
                agent_action="final_response",
                summary_output=f"Transcribed {len(transcript)} characters.",
                status=ToolStatus.SUCCESS,
                step_number=2,
                duration_ms=duration_ms,
                mode="live",
                task_type="voice",
            )

        return TranscriptionResult(
            execution_id=execution_id,
            ok=True,
            text=transcript.strip(),
            model_name=model_name,
            mime_type=mime_type,
            duration_ms=duration_ms,
        )
    except LLMConfigurationError as exc:
        err = str(exc)
    except Exception as exc:
        err = classify_gemini_error(exc, model_name=model_name)

    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    if log_traces:
        tracer.log_execution_lifecycle(
            execution_id=execution_id,
            user_task="[Voice STT] Transcribe recorded audio",
            agent_action="execution_error",
            summary_output=err[:260],
            status=ToolStatus.ERROR,
            step_number=1,
            error_message=err,
            duration_ms=duration_ms,
            mode="live",
            task_type="voice",
        )
    return TranscriptionResult(
        execution_id=execution_id,
        ok=False,
        text="",
        model_name=model_name,
        mime_type=mime_type,
        duration_ms=duration_ms,
        error_message=err,
    )


def synthesize_speech(
    text: str,
    *,
    lang_code: str = "en",
    slow: bool = False,
    settings: Settings | None = None,
    trace_logger: TraceLogger | None = None,
    log_traces: bool = True,
) -> SpeechSynthesisResult:
    """Convert text into playable in-memory MP3 audio using gTTS (cloud-compatible)."""
    cfg = settings or get_settings()
    execution_id = f"tts-{uuid.uuid4().hex[:10]}"
    tracer = trace_logger or TraceLogger(cfg.trace_log_path)
    t0 = time.perf_counter()

    spoken = _strip_markdown_for_speech(text)
    if not spoken:
        return SpeechSynthesisResult(
            execution_id=execution_id,
            ok=False,
            audio_bytes=b"",
            mime_type="audio/mp3",
            duration_ms=0.0,
            char_count=0,
            error_message="There is no readable text to convert into speech.",
        )

    truncated = False
    if len(spoken) > MAX_TTS_CHARS:
        spoken = spoken[:MAX_TTS_CHARS].rsplit(" ", 1)[0] + "."
        truncated = True

    try:
        from gtts import gTTS
    except ImportError:
        return SpeechSynthesisResult(
            execution_id=execution_id,
            ok=False,
            audio_bytes=b"",
            mime_type="audio/mp3",
            duration_ms=0.0,
            char_count=len(spoken),
            error_message="Package 'gTTS' is not installed. Run: pip install -r requirements.txt",
        )

    # gTTS uses tld for regional English accents
    tld = "com"
    base_lang = lang_code
    if lang_code == "en-GB":
        base_lang, tld = "en", "co.uk"
    elif lang_code == "en-IN":
        base_lang, tld = "en", "co.in"

    try:
        buf = io.BytesIO()
        tts = gTTS(text=spoken, lang=base_lang, tld=tld, slow=slow)
        tts.write_to_fp(buf)
        audio_bytes = buf.getvalue()
        if not audio_bytes:
            raise RuntimeError("TTS engine returned empty audio output.")
        duration_ms = round((time.perf_counter() - t0) * 1000, 2)

        if log_traces:
            tracer.log_event(
                ToolTraceEvent(
                    execution_id=execution_id,
                    step_number=1,
                    user_task=f"[Voice TTS] Synthesize {len(spoken)} chars",
                    agent_action="text_to_speech",
                    tool_name="voice_tts",
                    tool_input={
                        "lang": lang_code,
                        "slow": slow,
                        "char_count": len(spoken),
                        "truncated": truncated,
                    },
                    tool_output=f"Generated {len(audio_bytes)} bytes MP3 audio.",
                    selection_reason="Convert AI text response into spoken audio with gTTS.",
                    status=ToolStatus.SUCCESS,
                    duration_ms=duration_ms,
                    mode="live",
                    task_type="voice",
                )
            )
            tracer.log_execution_lifecycle(
                execution_id=execution_id,
                user_task=f"[Voice TTS] Synthesize {len(spoken)} chars",
                agent_action="final_response",
                summary_output=f"Generated {len(audio_bytes)} bytes MP3 audio.",
                status=ToolStatus.SUCCESS,
                step_number=2,
                duration_ms=duration_ms,
                mode="live",
                task_type="voice",
            )

        return SpeechSynthesisResult(
            execution_id=execution_id,
            ok=True,
            audio_bytes=audio_bytes,
            mime_type="audio/mp3",
            duration_ms=duration_ms,
            char_count=len(spoken),
        )
    except Exception as exc:
        duration_ms = round((time.perf_counter() - t0) * 1000, 2)
        err = f"Text-to-speech failed: {redact_secrets(str(exc))}. Check network access and try again."
        if log_traces:
            tracer.log_execution_lifecycle(
                execution_id=execution_id,
                user_task=f"[Voice TTS] Synthesize {len(spoken)} chars",
                agent_action="execution_error",
                summary_output=err[:260],
                status=ToolStatus.ERROR,
                step_number=1,
                error_message=err,
                duration_ms=duration_ms,
                mode="live",
                task_type="voice",
            )
        return SpeechSynthesisResult(
            execution_id=execution_id,
            ok=False,
            audio_bytes=b"",
            mime_type="audio/mp3",
            duration_ms=duration_ms,
            char_count=len(spoken),
            error_message=err,
        )
