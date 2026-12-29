"""Automated 6-stage AI Content Generation Pipeline for ContentVerse AI.

Orchestrates real Gemini calls across six sequential editorial stages:
1. Topic Analysis (optionally grounded via AgentPilot's existing web_search tool)
2. Content Outline Generation
3. Main Content Generation
4. Quality & Relevance Review
5. Grammar & Clarity Improvement
6. Final Content Generation (Title, Intro, Main sections, Conclusion, Hashtags)

Every progress callback reflects an actual completed/running stage — never fake timers.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

from langchain_core.messages import HumanMessage, SystemMessage

from config.settings import Settings, get_settings
from core.llm import (
    LLMConfigurationError,
    check_gemini_readiness,
    classify_gemini_error,
    create_gemini_llm,
    extract_response_text,
)
from core.schemas import ToolStatus, ToolTraceEvent
from tools.web_search import run_web_search
from tracing.logger import TraceLogger

CONTENT_TYPES = [
    "Blog article",
    "LinkedIn post",
    "Instagram caption",
    "Technical article",
    "Educational content",
    "Short summary",
]

WRITING_TONES = [
    "Professional",
    "Informative",
    "Creative",
    "Friendly",
    "Academic",
]

LENGTH_PRESETS: dict[str, str] = {
    "Short (150–300 words)": "150–300 words",
    "Medium (450–700 words)": "450–700 words",
    "Long (850–1,200 words)": "850–1,200 words",
}

PIPELINE_STAGE_DEFS: list[dict[str, Any]] = [
    {"number": 1, "key": "topic_analysis", "title": "Topic Analysis"},
    {"number": 2, "key": "outline", "title": "Content Outline"},
    {"number": 3, "key": "draft", "title": "Main Draft"},
    {"number": 4, "key": "review", "title": "Quality Review"},
    {"number": 5, "key": "polish", "title": "Grammar & Clarity"},
    {"number": 6, "key": "final", "title": "Final Content"},
]


@dataclass(frozen=True)
class ContentPipelineRequest:
    """User configuration for one automated content generation run."""

    topic: str
    content_type: str = "Blog article"
    target_audience: str = "General professionals"
    writing_tone: str = "Professional"
    target_length: str = "Medium (450–700 words)"
    keywords: str = ""
    use_web_research: bool = True


@dataclass
class PipelineStageRecord:
    """Real recorded output and timing for a single pipeline stage."""

    number: int
    key: str
    title: str
    status: str  # "pending" | "running" | "completed" | "error"
    output: str = ""
    duration_ms: float = 0.0
    detail: str = "Waiting"
    error_message: str | None = None


@dataclass
class ContentPipelineResult:
    """Complete output of a 6-stage ContentVerse pipeline run."""

    execution_id: str
    ok: bool
    request: ContentPipelineRequest
    final_content: str
    stages: list[PipelineStageRecord] = field(default_factory=list)
    sources: list[dict[str, str]] = field(default_factory=list)
    total_duration_ms: float = 0.0
    model_name: str = ""
    error_message: str | None = None


StageCallback = Callable[[list[PipelineStageRecord], str], None]


def build_initial_stage_records() -> list[PipelineStageRecord]:
    """Return fresh pending records for all 6 pipeline stages."""
    return [
        PipelineStageRecord(
            number=d["number"],
            key=d["key"],
            title=d["title"],
            status="pending",
            detail="Waiting",
        )
        for d in PIPELINE_STAGE_DEFS
    ]


def _invoke_stage(llm: Any, system_prompt: str, user_prompt: str) -> str:
    response = llm.invoke(
        [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
    )
    text = extract_response_text(response)
    if not text:
        raise RuntimeError("Model returned an empty stage response.")
    return text


def run_content_pipeline(
    request: ContentPipelineRequest,
    *,
    settings: Settings | None = None,
    trace_logger: TraceLogger | None = None,
    llm_override: Any | None = None,
    search_fn: Any | None = None,
    on_stage_update: StageCallback | None = None,
    log_traces: bool = True,
) -> ContentPipelineResult:
    """Execute the complete 6-stage automated content generation workflow."""
    cfg = settings or get_settings(reload_env=True)
    model_name = cfg.gemini_content_model or cfg.gemini_model
    execution_id = f"cnt-{uuid.uuid4().hex[:10]}"
    tracer = trace_logger or TraceLogger(cfg.trace_log_path)
    stages = build_initial_stage_records()
    sources: list[dict[str, str]] = []
    t_all = time.perf_counter()

    topic = (request.topic or "").strip()
    if not topic:
        return ContentPipelineResult(
            execution_id=execution_id,
            ok=False,
            request=request,
            final_content="",
            stages=stages,
            model_name=model_name,
            error_message="Please enter a topic before starting the content pipeline.",
        )

    if llm_override is None:
        ready, ready_msg = check_gemini_readiness(cfg)
        if not ready:
            return ContentPipelineResult(
                execution_id=execution_id,
                ok=False,
                request=request,
                final_content="",
                stages=stages,
                model_name=model_name,
                error_message=ready_msg,
            )

    def _notify(message: str) -> None:
        if on_stage_update is not None:
            try:
                on_stage_update(list(stages), message)
            except Exception:
                pass

    length_target = LENGTH_PRESETS.get(request.target_length, request.target_length)
    keywords_clean = (request.keywords or "").strip() or "None specified"
    audience = (request.target_audience or "").strip() or "General audience"

    brief = (
        f"Topic: {topic}\n"
        f"Content Type: {request.content_type}\n"
        f"Target Audience: {audience}\n"
        f"Writing Tone: {request.writing_tone}\n"
        f"Target Length: {length_target}\n"
        f"Keywords to weave in naturally: {keywords_clean}"
    )

    try:
        llm = llm_override if llm_override is not None else create_gemini_llm(
            cfg,
            model_override=model_name,
            temperature_override=0.45,
        )

        # ---- Stage 1: Topic Analysis (+ optional existing web_search tool) ----
        stages[0].status = "running"
        stages[0].detail = "Analyzing topic…"
        _notify("Stage 1/6 — Analyzing topic, audience angle, and key themes…")
        s_t0 = time.perf_counter()

        research_context = ""
        if request.use_web_research:
            stages[0].detail = "Researching web…"
            _notify("Stage 1/6 — Grounding topic with AgentPilot web_search tool…")
            if search_fn is not None:
                ws_resp = search_fn(topic, 4)
            else:
                ws_resp = run_web_search(topic, max_results=4, settings=cfg)
            if ws_resp.ok and ws_resp.results:
                research_context = ws_resp.to_agent_text()
                for item in ws_resp.results:
                    if item.url:
                        sources.append({"title": item.title or item.url, "url": item.url})
                if log_traces:
                    tracer.log_event(
                        ToolTraceEvent(
                            execution_id=execution_id,
                            step_number=1,
                            user_task=f"[Pipeline] {topic[:120]}",
                            agent_action="pipeline_web_research",
                            tool_name="web_search",
                            tool_input={"query": topic, "max_results": 4},
                            tool_output=research_context[:600],
                            selection_reason="Gather current factual context for content generation pipeline.",
                            status=ToolStatus.SUCCESS,
                            duration_ms=round((time.perf_counter() - s_t0) * 1000, 2),
                            mode="live",
                            task_type="content_pipeline",
                        )
                    )

        stage1_out = _invoke_stage(
            llm,
            "You are a senior editorial strategist. Analyze topics concisely without fabricating facts.",
            (
                f"{brief}\n\n"
                + (f"Recent Web Research Context:\n{research_context}\n\n" if research_context else "")
                + "Produce a sharp topic analysis covering: (1) core reader takeaway, "
                "(2) 3–5 key angles/subtopics, (3) reader pain points or curiosity hooks, "
                "and (4) factual cautions or framing notes."
            ),
        )
        stages[0].output = stage1_out
        stages[0].status = "completed"
        stages[0].duration_ms = round((time.perf_counter() - s_t0) * 1000, 2)
        stages[0].detail = f"{stages[0].duration_ms / 1000:.1f}s"
        _notify("Stage 1/6 complete — Topic analysis ready.")

        # ---- Stage 2: Content Outline Generation ----
        stages[1].status = "running"
        stages[1].detail = "Structuring outline…"
        _notify("Stage 2/6 — Generating structured editorial outline…")
        s_t0 = time.perf_counter()
        stage2_out = _invoke_stage(
            llm,
            "You are a content architect. Create crisp, logical outlines tailored to the format and audience.",
            (
                f"{brief}\n\nTopic Analysis:\n{stage1_out}\n\n"
                "Create a structured outline containing: a compelling working Title, "
                "Hook/Introduction goal, Main Sections with concise bullet points, "
                "Conclusion/CTA goal, and suggested hashtag themes (when relevant for the format)."
            ),
        )
        stages[1].output = stage2_out
        stages[1].status = "completed"
        stages[1].duration_ms = round((time.perf_counter() - s_t0) * 1000, 2)
        stages[1].detail = f"{stages[1].duration_ms / 1000:.1f}s"
        _notify("Stage 2/6 complete — Content outline ready.")

        # ---- Stage 3: Main Content Generation ----
        stages[2].status = "running"
        stages[2].detail = "Drafting content…"
        _notify("Stage 3/6 — Writing complete first draft…")
        s_t0 = time.perf_counter()
        stage3_out = _invoke_stage(
            llm,
            "You are an expert writer. Write engaging, accurate, well-structured content matching the requested tone and length.",
            (
                f"{brief}\n\nOutline:\n{stage2_out}\n\n"
                + (f"Web Research Notes (do not invent unverified figures):\n{research_context}\n\n" if research_context else "")
                + "Write the full first draft following the outline. Keep it authentic, vivid, and tailored to the audience."
            ),
        )
        stages[2].output = stage3_out
        stages[2].status = "completed"
        stages[2].duration_ms = round((time.perf_counter() - s_t0) * 1000, 2)
        stages[2].detail = f"{stages[2].duration_ms / 1000:.1f}s"
        _notify("Stage 3/6 complete — First draft written.")

        # ---- Stage 4: Quality & Relevance Review ----
        stages[3].status = "running"
        stages[3].detail = "Reviewing quality…"
        _notify("Stage 4/6 — Performing quality, tone, and relevance review…")
        s_t0 = time.perf_counter()
        stage4_out = _invoke_stage(
            llm,
            "You are a demanding managing editor. Provide concrete, actionable editorial feedback.",
            (
                f"{brief}\n\nDraft:\n{stage3_out}\n\n"
                "Review this draft critically for: (1) relevance to the topic and audience, "
                "(2) clarity and logical flow, (3) tone alignment, (4) keyword integration, "
                "(5) unsupported or vague claims, and (6) concrete edits to elevate quality."
            ),
        )
        stages[3].output = stage4_out
        stages[3].status = "completed"
        stages[3].duration_ms = round((time.perf_counter() - s_t0) * 1000, 2)
        stages[3].detail = f"{stages[3].duration_ms / 1000:.1f}s"
        _notify("Stage 4/6 complete — Editorial review finished.")

        # ---- Stage 5: Grammar & Clarity Improvement ----
        stages[4].status = "running"
        stages[4].detail = "Refining prose…"
        _notify("Stage 5/6 — Tightening grammar, rhythm, and readability…")
        s_t0 = time.perf_counter()
        stage5_out = _invoke_stage(
            llm,
            "You are a senior copy editor. Refine prose for crispness, natural flow, grammar, and punchy transitions.",
            (
                f"{brief}\n\nOriginal Draft:\n{stage3_out}\n\nEditorial Review:\n{stage4_out}\n\n"
                "Revise the draft incorporating the editorial review feedback. Fix grammar, remove fluff, "
                "improve sentence rhythm, and sharpen headings and transitions."
            ),
        )
        stages[4].output = stage5_out
        stages[4].status = "completed"
        stages[4].duration_ms = round((time.perf_counter() - s_t0) * 1000, 2)
        stages[4].detail = f"{stages[4].duration_ms / 1000:.1f}s"
        _notify("Stage 5/6 complete — Copy editing done.")

        # ---- Stage 6: Final Content Generation ----
        stages[5].status = "running"
        stages[5].detail = "Publishing final…"
        _notify("Stage 6/6 — Assembling publication-ready content…")
        s_t0 = time.perf_counter()
        final_out = _invoke_stage(
            llm,
            "You are the final publishing editor. Deliver ONLY the finished, publication-ready piece in clean Markdown — no preamble or meta commentary.",
            (
                f"{brief}\n\nRefined Draft:\n{stage5_out}\n\n"
                "Produce the polished final content ready to publish with:\n"
                "- A compelling **Title** (H1 `# `)\n"
                "- Engaging **Introduction**\n"
                "- Well-structured **Main sections** (adapted naturally to the content type)\n"
                "- Strong **Conclusion** or call-to-action\n"
                "- Relevant **Hashtags** line at the end when appropriate (especially LinkedIn, Instagram, Blog)\n"
                "Return ONLY the final piece."
            ),
        )
        stages[5].output = final_out
        stages[5].status = "completed"
        stages[5].duration_ms = round((time.perf_counter() - s_t0) * 1000, 2)
        stages[5].detail = f"{stages[5].duration_ms / 1000:.1f}s"
        _notify("All 6 stages complete — Content is ready.")

        total_ms = round((time.perf_counter() - t_all) * 1000, 2)

        if log_traces:
            tracer.log_event(
                ToolTraceEvent(
                    execution_id=execution_id,
                    step_number=2 if sources else 1,
                    user_task=f"[Pipeline] {request.content_type}: {topic[:110]}",
                    agent_action="content_pipeline_completed",
                    tool_name="content_pipeline",
                    tool_input={
                        "content_type": request.content_type,
                        "tone": request.writing_tone,
                        "target_length": request.target_length,
                        "web_research": request.use_web_research,
                        "stages_completed": 6,
                    },
                    tool_output=(final_out[:420] + "...") if len(final_out) > 420 else final_out,
                    selection_reason="Run 6-stage automated editorial content pipeline.",
                    status=ToolStatus.SUCCESS,
                    duration_ms=total_ms,
                    mode="live",
                    task_type="content_pipeline",
                )
            )
            tracer.log_execution_lifecycle(
                execution_id=execution_id,
                user_task=f"[Pipeline] {request.content_type}: {topic[:110]}",
                agent_action="final_response",
                summary_output=f"Generated {len(final_out)} chars across 6 stages.",
                status=ToolStatus.SUCCESS,
                step_number=3 if sources else 2,
                duration_ms=total_ms,
                mode="live",
                task_type="content_pipeline",
            )

        return ContentPipelineResult(
            execution_id=execution_id,
            ok=True,
            request=request,
            final_content=final_out,
            stages=stages,
            sources=sources,
            total_duration_ms=total_ms,
            model_name=model_name,
        )

    except LLMConfigurationError as exc:
        err = str(exc)
    except Exception as exc:
        err = classify_gemini_error(exc, model_name=model_name)

    for stg in stages:
        if stg.status == "running":
            stg.status = "error"
            stg.detail = "Failed"
            stg.error_message = err
            break

    total_ms = round((time.perf_counter() - t_all) * 1000, 2)
    _notify(f"Pipeline stopped: {err[:120]}")
    if log_traces:
        tracer.log_execution_lifecycle(
            execution_id=execution_id,
            user_task=f"[Pipeline] {request.content_type}: {topic[:110]}",
            agent_action="execution_error",
            summary_output=err[:260],
            status=ToolStatus.ERROR,
            step_number=len([s for s in stages if s.status == "completed"]) + 1,
            error_message=err,
            duration_ms=total_ms,
            mode="live",
            task_type="content_pipeline",
        )
    return ContentPipelineResult(
        execution_id=execution_id,
        ok=False,
        request=request,
        final_content="",
        stages=stages,
        sources=sources,
        total_duration_ms=total_ms,
        model_name=model_name,
        error_message=err,
    )
