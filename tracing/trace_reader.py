"""Utilities to read, group, and summarize AgentPilot AI JSONL execution traces."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from config.settings import get_settings
from core.schemas import ToolStatus, ToolTraceEvent

INTERNAL_TOOL_MARKERS = {"__execution__", "none", ""}


def read_trace_events(log_path: Path | str | None = None) -> list[ToolTraceEvent]:
    """Load all valid ToolTraceEvent records from the JSONL trace file."""
    path = Path(log_path) if log_path is not None else get_settings().trace_log_path
    if not path.exists():
        return []

    events: list[ToolTraceEvent] = []
    try:
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                raw = line.strip()
                if not raw:
                    continue
                try:
                    data = json.loads(raw)
                    events.append(ToolTraceEvent.model_validate(data))
                except (json.JSONDecodeError, ValueError):
                    continue
    except OSError:
        return []
    return events


def is_real_tool_event(event: ToolTraceEvent) -> bool:
    """Return True if the trace event represents an actual tool call."""
    return event.tool_name not in INTERNAL_TOOL_MARKERS


def infer_task_type(event: ToolTraceEvent) -> str:
    """Resolve task_type with backward compatibility for legacy AgentPilot traces."""
    raw = (getattr(event, "task_type", "") or "").strip().lower()
    if raw and raw != "agent":
        return raw
    if event.tool_name in {"vision_analysis", "image_analysis"}:
        return "vision"
    if event.tool_name in {"voice_stt", "voice_tts", "speech_to_text", "text_to_speech"}:
        return "voice"
    if event.tool_name in {"content_pipeline", "pipeline_stage"}:
        return "content_pipeline"
    return raw or "agent"


def group_executions(
    events: list[ToolTraceEvent],
    include_modes: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Group trace events by execution_id, newest first."""
    grouped: dict[str, list[ToolTraceEvent]] = defaultdict(list)
    for event in events:
        if include_modes and event.mode not in include_modes:
            continue
        grouped[event.execution_id].append(event)

    executions: list[dict[str, Any]] = []
    for execution_id, evs in grouped.items():
        evs_sorted = sorted(evs, key=lambda item: (item.step_number, item.timestamp))
        tool_events = [e for e in evs_sorted if is_real_tool_event(e)]
        lifecycle_events = [e for e in evs_sorted if not is_real_tool_event(e)]

        task_types = [infer_task_type(e) for e in evs_sorted]
        primary_task_type = next((t for t in task_types if t != "agent"), "agent")

        tools_used = list(dict.fromkeys(e.tool_name for e in tool_events))
        successful_tool_calls = sum(1 for e in tool_events if e.status == ToolStatus.SUCCESS)
        failed_tool_calls = sum(1 for e in tool_events if e.status == ToolStatus.ERROR)

        if lifecycle_events:
            last_lifecycle = lifecycle_events[-1]
            final_status = "success" if last_lifecycle.status == ToolStatus.SUCCESS else "error"
            if last_lifecycle.agent_action == "max_iterations_reached":
                final_status = "max_iterations"
            elif last_lifecycle.agent_action == "execution_partial":
                final_status = "partial"
            error_message = last_lifecycle.error_message
            total_duration_ms = last_lifecycle.duration_ms
        else:
            final_status = "success" if failed_tool_calls == 0 else "partial"
            error_message = next((e.error_message for e in tool_events if e.error_message), None)
            total_duration_ms = sum(e.duration_ms or 0.0 for e in tool_events) or None

        executions.append(
            {
                "execution_id": execution_id,
                "timestamp": evs_sorted[0].timestamp,
                "user_task": evs_sorted[0].user_task,
                "mode": evs_sorted[0].mode,
                "task_type": primary_task_type,
                "final_status": final_status,
                "total_tool_calls": len(tool_events),
                "successful_tool_calls": successful_tool_calls,
                "failed_tool_calls": failed_tool_calls,
                "tools_used": tools_used,
                "duration_ms": round(total_duration_ms, 2) if total_duration_ms is not None else None,
                "error_message": error_message,
                "events": [e.model_dump(mode="json") for e in evs_sorted],
                "tool_events": [e.model_dump(mode="json") for e in tool_events],
            }
        )

    executions.sort(key=lambda item: item["timestamp"], reverse=True)
    return executions


def get_trace_metrics(
    log_path: Path | str | None = None,
    include_modes: set[str] | None = None,
) -> dict[str, Any]:
    """Compute aggregate dashboard metrics from persisted JSONL traces."""
    events = read_trace_events(log_path)
    executions = group_executions(events, include_modes=include_modes)

    total_executions = len(executions)
    successful_executions = sum(1 for ex in executions if ex["final_status"] == "success")
    failed_executions = sum(1 for ex in executions if ex["final_status"] == "error")
    partial_only_executions = sum(1 for ex in executions if ex["final_status"] == "partial")
    max_iter_executions = sum(1 for ex in executions if ex["final_status"] == "max_iterations")
    partial_executions = partial_only_executions + max_iter_executions

    mode_counter: Counter[str] = Counter(ex["mode"] for ex in executions)
    task_type_counter: Counter[str] = Counter(ex["task_type"] for ex in executions)
    tool_counter: Counter[str] = Counter()
    total_tool_calls = 0
    successful_tool_calls = 0
    failed_tool_calls = 0

    for ex in executions:
        total_tool_calls += ex["total_tool_calls"]
        successful_tool_calls += ex["successful_tool_calls"]
        failed_tool_calls += ex["failed_tool_calls"]
        for event in ex["tool_events"]:
            tool_counter[event["tool_name"]] += 1

    durations = [ex["duration_ms"] for ex in executions if ex.get("duration_ms") is not None]
    avg_duration_ms = round(sum(durations) / len(durations), 1) if durations else 0.0

    return {
        "total_executions": total_executions,
        "successful_executions": successful_executions,
        "failed_executions": failed_executions,
        "partial_executions": partial_executions,
        "partial_only_executions": partial_only_executions,
        "max_iterations_executions": max_iter_executions,
        "mode_breakdown": dict(mode_counter),
        "task_type_breakdown": dict(task_type_counter),
        "total_tool_calls": total_tool_calls,
        "successful_tool_calls": successful_tool_calls,
        "failed_tool_calls": failed_tool_calls,
        "tools_breakdown": dict(tool_counter),
        "avg_duration_ms": avg_duration_ms,
        "recent_executions": executions[:10],
    }
