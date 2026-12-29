"""Vision Studio service — real multimodal image understanding via Google Gemini.

Validates PNG/JPG/JPEG/WEBP images safely in memory with Pillow, encodes actual
image bytes as a data URI, sends them to a vision-capable Gemini model, and
logs redacted execution traces (without storing raw image bytes).
"""

from __future__ import annotations

import base64
import io
import time
import uuid
from dataclasses import dataclass
from typing import Any, Sequence

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from PIL import Image, UnidentifiedImageError

from config.settings import Settings, get_settings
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

ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "JPG", "WEBP"}
ALLOWED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
MAX_IMAGE_BYTES = 12 * 1024 * 1024  # 12 MB safety ceiling
MAX_IMAGE_DIMENSION = 2048  # Resize oversized uploads in memory for reliable latency

VISION_PRESETS: dict[str, str] = {
    "Detailed Description": (
        "Provide a clear, structured, detailed description of this image, covering "
        "the primary subject, setting, composition, colors, and notable details."
    ),
    "Extract Visible Text (OCR)": (
        "Extract and transcribe all clearly visible text from this image accurately, "
        "preserving hierarchy, labels, numbers, and table structure where present. "
        "If no text is visible, state that clearly."
    ),
    "Explain Chart or Diagram": (
        "Explain this chart, graph, or diagram in simple, clear English. Identify "
        "axes/labels/components, key trends or relationships, exact readable numbers, "
        "and the main takeaway."
    ),
    "Identify Objects & Elements": (
        "List and briefly describe the distinct objects, visual elements, UI components, "
        "or symbols visible in this image. Organize them logically by category or position."
    ),
}

VISION_SYSTEM_PROMPT = (
    "You are ContentVerse Vision Studio, a precise multimodal visual analyst. "
    "Analyze ONLY what is actually present in the provided image. "
    "Be honest about unclear, blurry, or cropped details — never fabricate text, "
    "numbers, or objects that cannot be seen. Present responses in clean, scannable Markdown."
)


@dataclass(frozen=True)
class ValidatedImage:
    """Validated in-memory image metadata and normalized bytes ready for Gemini."""

    filename: str
    mime_type: str
    format_name: str
    width: int
    height: int
    original_bytes_len: int
    encoded_bytes: bytes
    data_uri: str


@dataclass(frozen=True)
class VisionAnalysisResult:
    """Result from a single real Gemini vision analysis turn."""

    execution_id: str
    ok: bool
    answer: str
    model_name: str
    duration_ms: float
    prompt: str
    error_message: str | None = None


def validate_and_prepare_image(
    raw_bytes: bytes,
    filename: str = "image.png",
) -> tuple[ValidatedImage | None, str | None]:
    """Validate uploaded image bytes with Pillow and prepare a safe JPEG/PNG data URI.

    Returns:
        (ValidatedImage, None) on success, or (None, user_friendly_error) on failure.
    """
    if not raw_bytes:
        return None, "The uploaded image file is empty. Please upload a valid PNG, JPG, JPEG, or WEBP image."

    if len(raw_bytes) > MAX_IMAGE_BYTES:
        mb = len(raw_bytes) / (1024 * 1024)
        return None, f"Image is too large ({mb:.1f} MB). Maximum supported size is {MAX_IMAGE_BYTES // (1024 * 1024)} MB."

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.load()
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                return (
                    None,
                    f"Unsupported image format '{fmt or 'unknown'}'. Please upload PNG, JPG, JPEG, or WEBP.",
                )

            width, height = img.size
            if width <= 0 or height <= 0:
                return None, "The uploaded image has invalid dimensions."

            # Resize very large images gently in memory while preserving aspect ratio
            working = img.copy()
            if max(width, height) > MAX_IMAGE_DIMENSION:
                working.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.LANCZOS)

            buffer = io.BytesIO()
            if fmt == "PNG" or working.mode in {"RGBA", "LA", "P"}:
                if working.mode not in {"RGB", "RGBA"}:
                    working = working.convert("RGBA" if "A" in working.mode else "RGB")
                working.save(buffer, format="PNG", optimize=True)
                out_mime = "image/png"
                out_fmt = "PNG"
            elif fmt == "WEBP":
                if working.mode not in {"RGB", "RGBA"}:
                    working = working.convert("RGB")
                working.save(buffer, format="WEBP", quality=90)
                out_mime = "image/webp"
                out_fmt = "WEBP"
            else:
                working = working.convert("RGB")
                working.save(buffer, format="JPEG", quality=90)
                out_mime = "image/jpeg"
                out_fmt = "JPEG"

            encoded = buffer.getvalue()
            b64 = base64.b64encode(encoded).decode("ascii")
            data_uri = f"data:{out_mime};base64,{b64}"

            return (
                ValidatedImage(
                    filename=filename or "image",
                    mime_type=out_mime,
                    format_name=out_fmt,
                    width=width,
                    height=height,
                    original_bytes_len=len(raw_bytes),
                    encoded_bytes=encoded,
                    data_uri=data_uri,
                ),
                None,
            )
    except UnidentifiedImageError:
        return None, "Could not decode this file as an image. Ensure it is a valid PNG, JPG, JPEG, or WEBP file."
    except Exception as exc:
        return None, f"Unable to process the uploaded image: {exc}"


def analyze_image(
    image: ValidatedImage,
    prompt: str,
    *,
    conversation_history: Sequence[dict[str, str]] | None = None,
    settings: Settings | None = None,
    trace_logger: TraceLogger | None = None,
    llm_override: Any | None = None,
    log_traces: bool = True,
) -> VisionAnalysisResult:
    """Send the actual image bytes + user question to a vision-capable Gemini model."""
    cfg = settings or get_settings(reload_env=True)
    model_name = cfg.gemini_vision_model or cfg.gemini_model
    execution_id = f"vis-{uuid.uuid4().hex[:10]}"
    tracer = trace_logger or TraceLogger(cfg.trace_log_path)
    cleaned_prompt = (prompt or "").strip()
    t0 = time.perf_counter()

    if not cleaned_prompt:
        return VisionAnalysisResult(
            execution_id=execution_id,
            ok=False,
            answer="",
            model_name=model_name,
            duration_ms=0.0,
            prompt="",
            error_message="Please enter a question or choose a quick analysis preset.",
        )

    if llm_override is None:
        ready, ready_msg = check_gemini_readiness(cfg)
        if not ready:
            return VisionAnalysisResult(
                execution_id=execution_id,
                ok=False,
                answer="",
                model_name=model_name,
                duration_ms=0.0,
                prompt=cleaned_prompt,
                error_message=ready_msg,
            )
        compat_ok, compat_msg = check_model_modality_support(model_name, modality="vision")
        if not compat_ok:
            return VisionAnalysisResult(
                execution_id=execution_id,
                ok=False,
                answer="",
                model_name=model_name,
                duration_ms=0.0,
                prompt=cleaned_prompt,
                error_message=compat_msg,
            )

    # Build multimodal message list (image attached to initial turn so follow-ups keep real visual grounding)
    messages: list[Any] = [SystemMessage(content=VISION_SYSTEM_PROMPT)]
    history = list(conversation_history or [])

    if history:
        first_turn = history[0]
        messages.append(
            HumanMessage(
                content=[
                    {"type": "text", "text": first_turn.get("question", "Analyze this image.")},
                    {"type": "image_url", "image_url": {"url": image.data_uri}},
                ]
            )
        )
        if first_turn.get("answer"):
            messages.append(AIMessage(content=first_turn["answer"]))
        for turn in history[1:]:
            if turn.get("question"):
                messages.append(HumanMessage(content=turn["question"]))
            if turn.get("answer"):
                messages.append(AIMessage(content=turn["answer"]))
        messages.append(HumanMessage(content=cleaned_prompt))
    else:
        messages.append(
            HumanMessage(
                content=[
                    {"type": "text", "text": cleaned_prompt},
                    {"type": "image_url", "image_url": {"url": image.data_uri}},
                ]
            )
        )

    try:
        llm = llm_override if llm_override is not None else create_gemini_llm(
            cfg,
            model_override=model_name,
            temperature_override=0.2,
        )
        response = llm.invoke(messages)
        answer = extract_response_text(response)
        if not answer:
            answer = "The vision model returned an empty response. Try rephrasing your question."
        duration_ms = round((time.perf_counter() - t0) * 1000, 2)

        if log_traces:
            tracer.log_event(
                ToolTraceEvent(
                    execution_id=execution_id,
                    step_number=1,
                    user_task=f"[Vision] {cleaned_prompt[:140]}",
                    agent_action="vision_image_analysis",
                    tool_name="vision_analysis",
                    tool_input={
                        "model": model_name,
                        "image_format": image.format_name,
                        "dimensions": f"{image.width}x{image.height}",
                        "size_bytes": image.original_bytes_len,
                        "follow_up_turn": bool(history),
                    },
                    tool_output=(answer[:500] + "...") if len(answer) > 500 else answer,
                    selection_reason=f"Analyze uploaded {image.format_name} image with Gemini multimodal vision.",
                    status=ToolStatus.SUCCESS,
                    duration_ms=duration_ms,
                    mode="live",
                    task_type="vision",
                )
            )
            tracer.log_execution_lifecycle(
                execution_id=execution_id,
                user_task=f"[Vision] {cleaned_prompt[:140]}",
                agent_action="final_response",
                summary_output=(answer[:260] + "...") if len(answer) > 260 else answer,
                status=ToolStatus.SUCCESS,
                step_number=2,
                duration_ms=duration_ms,
                mode="live",
                task_type="vision",
            )

        return VisionAnalysisResult(
            execution_id=execution_id,
            ok=True,
            answer=answer,
            model_name=model_name,
            duration_ms=duration_ms,
            prompt=cleaned_prompt,
        )
    except LLMConfigurationError as exc:
        err = str(exc)
    except Exception as exc:
        err = classify_gemini_error(exc, model_name=model_name)

    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    if log_traces:
        tracer.log_execution_lifecycle(
            execution_id=execution_id,
            user_task=f"[Vision] {cleaned_prompt[:140]}",
            agent_action="execution_error",
            summary_output=err[:260],
            status=ToolStatus.ERROR,
            step_number=1,
            error_message=err,
            duration_ms=duration_ms,
            mode="live",
            task_type="vision",
        )
    return VisionAnalysisResult(
        execution_id=execution_id,
        ok=False,
        answer="",
        model_name=model_name,
        duration_ms=duration_ms,
        prompt=cleaned_prompt,
        error_message=err,
    )
