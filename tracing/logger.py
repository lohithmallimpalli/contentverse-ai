"""JSONL execution trace logger for AgentPilot AI."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from config.settings import get_settings, redact_secrets
from core.schemas import ToolStatus, ToolTraceEvent

_WRITE_LOCK = threading.Lock()


class TraceLogger:
    """Thread-safe JSONL logger recording observable agent actions and tool events."""

    def __init__(self, log_path: Path | str | None = None) -> None:
        settings = get_settings()
        self.log_path = Path(log_path) if log_path is not None else settings.trace_log_path

    def _ensure_parent(self) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _sanitize_value(value: Any) -> Any:
        if isinstance(value, str):
            return redact_secrets(value)
        if isinstance(value, dict):
            return {str(k): TraceLogger._sanitize_value(v) for k, v in value.items()}
        if isinstance(value, list):
            return [TraceLogger._sanitize_value(v) for v in value]
        return value

    def log_event(self, event: ToolTraceEvent) -> bool:
        """Append a single ToolTraceEvent as one JSON line.

        Returns True on success, False if writing failed.
        """
        payload = event.model_dump(mode="json")
        payload["user_task"] = redact_secrets(str(payload.get("user_task", "")))
        payload["agent_action"] = redact_secrets(str(payload.get("agent_action", "")))
        payload["tool_input"] = self._sanitize_value(payload.get("tool_input", ""))
        payload["tool_output"] = redact_secrets(str(payload.get("tool_output", "")))
        payload["selection_reason"] = redact_secrets(str(payload.get("selection_reason", "")))
        if payload.get("error_message"):
            payload["error_message"] = redact_secrets(str(payload["error_message"]))

        try:
            self._ensure_parent()
            line = json.dumps(payload, ensure_ascii=False)
            with _WRITE_LOCK:
                with self.log_path.open("a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
            return True
        except OSError:
            return False

    def log_execution_lifecycle(
        self,
        *,
        execution_id: str,
        user_task: str,
        agent_action: str,
        summary_output: str,
        status: ToolStatus,
        step_number: int = 1,
        error_message: str | None = None,
        duration_ms: float | None = None,
        mode: str = "live",
        task_type: str = "agent",
    ) -> bool:
        """Log an execution-level lifecycle event (completion or failure without tool call)."""
        event = ToolTraceEvent(
            execution_id=execution_id,
            step_number=step_number,
            user_task=user_task,
            agent_action=agent_action,
            tool_name="__execution__",
            tool_input={"task": user_task},
            tool_output=summary_output,
            selection_reason="Execution lifecycle status record",
            status=status,
            error_message=error_message,
            duration_ms=duration_ms,
            mode=mode,
            task_type=task_type,
        )
        return self.log_event(event)
