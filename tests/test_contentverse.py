"""Unit tests for ContentVerse AI multimodal services, pipeline, and tracing extensions."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage
from PIL import Image

from config.settings import get_settings
from core.llm import check_model_modality_support
from core.schemas import ToolStatus, ToolTraceEvent, WebSearchResponse, SearchResultItem
from services.content_pipeline import (
    ContentPipelineRequest,
    run_content_pipeline,
)
from services.vision_service import analyze_image, validate_and_prepare_image
from services.voice_service import (
    _strip_markdown_for_speech,
    detect_audio_mime_type,
    transcribe_audio,
    validate_audio_bytes,
)
from tracing.logger import TraceLogger
from tracing.trace_reader import group_executions, infer_task_type, read_trace_events


class _FakeLLM:
    """Deterministic stub returning predictable text for unit tests."""

    def __init__(self, reply: str = "Mocked multimodal response") -> None:
        self.reply = reply
        self.calls: list[Any] = []

    def invoke(self, messages: Any) -> AIMessage:
        self.calls.append(messages)
        return AIMessage(content=self.reply)


def _make_sample_png_bytes(width: int = 64, height: int = 48, color: tuple[int, int, int] = (255, 101, 77)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color=color)
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_validate_and_prepare_image_valid_png() -> None:
    raw = _make_sample_png_bytes(120, 80)
    validated, err = validate_and_prepare_image(raw, "chart.png")
    assert err is None
    assert validated is not None
    assert validated.format_name == "PNG"
    assert validated.mime_type == "image/png"
    assert validated.width == 120
    assert validated.height == 80
    assert validated.data_uri.startswith("data:image/png;base64,")


def test_validate_and_prepare_image_rejects_empty_and_corrupt() -> None:
    v1, e1 = validate_and_prepare_image(b"", "empty.png")
    assert v1 is None and e1 is not None and "empty" in e1.lower()

    v2, e2 = validate_and_prepare_image(b"not an image at all", "fake.png")
    assert v2 is None and e2 is not None and "decode" in e2.lower()


def test_analyze_image_sends_real_image_uri_and_traces(tmp_path: Path) -> None:
    raw = _make_sample_png_bytes()
    validated, _ = validate_and_prepare_image(raw, "sample.png")
    assert validated is not None

    log_path = tmp_path / "traces.jsonl"
    tracer = TraceLogger(log_path)
    fake_llm = _FakeLLM("This is a coral rectangle.")

    res = analyze_image(
        validated,
        "Describe this image.",
        llm_override=fake_llm,
        trace_logger=tracer,
        log_traces=True,
    )
    assert res.ok is True
    assert "coral" in res.answer.lower()
    # Verify actual image data URI was sent in the multimodal HumanMessage
    sent_messages = fake_llm.calls[0]
    human_content = sent_messages[1].content
    assert isinstance(human_content, list)
    assert any(part.get("type") == "image_url" and "data:image/png;base64," in part["image_url"]["url"] for part in human_content)

    # Verify trace does NOT contain raw base64 image data and tags task_type="vision"
    events = read_trace_events(log_path)
    assert len(events) == 2
    assert infer_task_type(events[0]) == "vision"
    assert "data:image/png;base64," not in log_path.read_text(encoding="utf-8")


def test_voice_validation_and_transcription_stub(tmp_path: Path) -> None:
    mime, err = detect_audio_mime_type("memo.webm", None)
    assert err is None and mime == "audio/webm"

    bad_mime, bad_err = detect_audio_mime_type("notes.xyz", None)
    assert bad_mime is None and bad_err is not None

    _, empty_err = validate_audio_bytes(b"", "clip.wav")
    assert empty_err is not None

    _, tiny_err = validate_audio_bytes(b"123", "clip.wav")
    assert tiny_err is not None

    fake_audio = b"RIFF" + b"\x00" * 300
    log_path = tmp_path / "voice_traces.jsonl"
    tracer = TraceLogger(log_path)
    res = transcribe_audio(
        fake_audio,
        filename="clip.wav",
        llm_override=_FakeLLM("Compare India and China population"),
        trace_logger=tracer,
        log_traces=True,
    )
    assert res.ok is True
    assert "India" in res.text
    events = read_trace_events(log_path)
    assert infer_task_type(events[0]) == "voice"


def test_strip_markdown_for_speech() -> None:
    cleaned = _strip_markdown_for_speech("# Hello **World** — see [Docs](https://example.com) `code`")
    assert "https://" not in cleaned
    assert "#" not in cleaned
    assert "Hello World" in cleaned


def test_content_pipeline_six_stages_and_tracing(tmp_path: Path) -> None:
    log_path = tmp_path / "pipe_traces.jsonl"
    tracer = TraceLogger(log_path)
    fake_llm = _FakeLLM("# Test Title\n\nPolished test paragraph.\n\n#ContentVerseAI")
    updates: list[str] = []

    def _fake_search(query: str, max_results: int = 4) -> WebSearchResponse:
        return WebSearchResponse(
            query=query,
            provider="mock",
            ok=True,
            results=[
                SearchResultItem(
                    title="Example Research",
                    url="https://example.org/research",
                    snippet="Verified context snippet.",
                    source="mock",
                )
            ],
        )

    req = ContentPipelineRequest(
        topic="Responsible multimodal AI workflows",
        content_type="Blog article",
        target_audience="Developers",
        writing_tone="Informative",
        target_length="Short (150–300 words)",
        keywords="multimodal, evaluation",
        use_web_research=True,
    )
    result = run_content_pipeline(
        req,
        llm_override=fake_llm,
        search_fn=_fake_search,
        trace_logger=tracer,
        on_stage_update=lambda _stages, msg: updates.append(msg),
        log_traces=True,
    )
    assert result.ok is True
    assert len(result.stages) == 6
    assert all(s.status == "completed" for s in result.stages)
    assert len(fake_llm.calls) == 6
    assert len(result.sources) == 1
    assert any("Stage 1/6" in m for m in updates)
    assert any("All 6 stages complete" in m for m in updates)

    grouped = group_executions(read_trace_events(log_path))
    assert len(grouped) == 1
    assert grouped[0]["task_type"] == "content_pipeline"
    assert "web_search" in grouped[0]["tools_used"]


def test_modality_compatibility_check_and_settings() -> None:
    ok, _ = check_model_modality_support("gemini-3.5-flash-lite", "vision")
    assert ok is True
    bad, msg = check_model_modality_support("text-embedding-004", "vision")
    assert bad is False and "does not support" in msg.lower()
    cfg = get_settings()
    assert cfg.app_name == "ContentVerse AI"
    assert cfg.gemini_vision_model
    assert cfg.gemini_audio_model
    assert cfg.gemini_content_model


def test_legacy_trace_event_defaults_to_agent() -> None:
    ev = ToolTraceEvent(
        execution_id="exec-legacy",
        user_task="Legacy run",
        agent_action="Executed tool 'calculator'",
        tool_name="calculator",
        tool_input={"expression": "2+2"},
        tool_output="4",
        selection_reason="test",
        status=ToolStatus.SUCCESS,
    )
    assert infer_task_type(ev) == "agent"
