"""Application settings and environment configuration for ContentVerse AI.

Preserves all AgentPilot AI configuration keys while adding Streamlit Cloud
Secrets support and configurable model names for Vision, Voice, and Content
Pipeline workflows.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _read_streamlit_secret(key: str) -> str | None:
    """Safely read a key from Streamlit secrets when running inside Streamlit Cloud.

    Returns None outside Streamlit or when secrets are not configured so CLI runs
    and pytest suites keep working identically.
    """
    try:
        import streamlit as st

        secrets: Any = st.secrets
        if key in secrets:
            val = secrets[key]
            if val is not None:
                text = str(val).strip()
                if text:
                    return text
        for section in ("gemini", "api_keys", "general"):
            if section in secrets and isinstance(secrets[section], dict):
                val = secrets[section].get(key)
                if val is not None:
                    text = str(val).strip()
                    if text:
                        return text
    except Exception:
        return None
    return None


def _get_env_or_secret(key: str, default: str | None = None) -> str | None:
    """Resolve configuration value from os.environ first, then st.secrets."""
    env_val = os.getenv(key)
    if env_val is not None and env_val.strip() != "":
        return env_val.strip()
    secret_val = _read_streamlit_secret(key)
    if secret_val is not None and secret_val.strip() != "":
        return secret_val.strip()
    return default


def _parse_int(env_key: str, default: int, min_value: int = 1) -> int:
    raw = _get_env_or_secret(env_key)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw.strip())
        return max(min_value, value)
    except ValueError:
        return default


def _parse_float(env_key: str, default: float, min_value: float = 0.0, max_value: float = 2.0) -> float:
    raw = _get_env_or_secret(env_key)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw.strip())
        return min(max_value, max(min_value, value))
    except ValueError:
        return default


def _resolve_path(raw_path: str | None, fallback: Path) -> Path:
    if not raw_path or not raw_path.strip():
        return fallback
    candidate = Path(raw_path.strip())
    return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings loaded from environment variables or Streamlit secrets."""

    app_name: str = "ContentVerse AI"
    app_tagline: str = "Create smarter. Speak naturally. Imagine more."
    persona_name: str = "AgentPilot Research Intelligence"

    gemini_api_key: str | None = None
    gemini_model: str = DEFAULT_GEMINI_MODEL
    gemini_vision_model: str = DEFAULT_GEMINI_MODEL
    gemini_audio_model: str = DEFAULT_GEMINI_MODEL
    gemini_content_model: str = DEFAULT_GEMINI_MODEL
    gemini_temperature: float = 0.1

    agent_max_iterations: int = 12
    agent_request_timeout: int = 60

    search_provider: str = "duckduckgo"
    search_max_results: int = 5
    tavily_api_key: str | None = None

    trace_log_path: Path = PROJECT_ROOT / "logs" / "agent_traces.jsonl"
    evaluation_dataset_path: Path = PROJECT_ROOT / "evaluation" / "dataset.json"
    evaluation_results_dir: Path = PROJECT_ROOT / "evaluation" / "results"

    @property
    def has_gemini_api_key(self) -> bool:
        """Return True if a non-placeholder GEMINI_API_KEY is configured."""
        if not self.gemini_api_key:
            return False
        cleaned = self.gemini_api_key.strip()
        placeholders = {
            "",
            "your_gemini_api_key_here",
            "your_api_key_here",
            "REPLACE_ME",
        }
        return cleaned not in placeholders

    @property
    def has_tavily_api_key(self) -> bool:
        """Return True if a non-empty Tavily API key is configured."""
        return bool(self.tavily_api_key and self.tavily_api_key.strip())

    @property
    def api_key_source(self) -> str:
        """Return non-sensitive indicator of where GEMINI_API_KEY was loaded from."""
        if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_API_KEY", "").strip():
            return "environment / .env"
        if _read_streamlit_secret("GEMINI_API_KEY"):
            return "Streamlit Secrets"
        return "not configured"

    def safe_summary(self) -> dict[str, object]:
        """Return non-sensitive configuration metadata for display and diagnostics."""
        return {
            "app_name": self.app_name,
            "persona_name": self.persona_name,
            "gemini_api_key_configured": self.has_gemini_api_key,
            "api_key_source": self.api_key_source,
            "gemini_model": self.gemini_model,
            "gemini_vision_model": self.gemini_vision_model,
            "gemini_audio_model": self.gemini_audio_model,
            "gemini_content_model": self.gemini_content_model,
            "gemini_temperature": self.gemini_temperature,
            "agent_max_iterations": self.agent_max_iterations,
            "search_provider": self.search_provider,
            "search_max_results": self.search_max_results,
            "tavily_api_key_configured": self.has_tavily_api_key,
            "trace_log_path": str(self.trace_log_path),
            "evaluation_dataset_path": str(self.evaluation_dataset_path),
            "evaluation_results_dir": str(self.evaluation_results_dir),
        }


def get_settings(reload_env: bool = False) -> Settings:
    """Load and return current application settings from environment or Streamlit secrets."""
    if reload_env:
        load_dotenv(PROJECT_ROOT / ".env", override=True)

    base_model = (
        _get_env_or_secret("GEMINI_MODEL", DEFAULT_GEMINI_MODEL) or DEFAULT_GEMINI_MODEL
    ).strip() or DEFAULT_GEMINI_MODEL

    vision_model = (
        _get_env_or_secret("GEMINI_VISION_MODEL") or base_model
    ).strip() or base_model
    audio_model = (
        _get_env_or_secret("GEMINI_AUDIO_MODEL") or base_model
    ).strip() or base_model
    content_model = (
        _get_env_or_secret("GEMINI_CONTENT_MODEL") or base_model
    ).strip() or base_model

    return Settings(
        gemini_api_key=_get_env_or_secret("GEMINI_API_KEY"),
        gemini_model=base_model,
        gemini_vision_model=vision_model,
        gemini_audio_model=audio_model,
        gemini_content_model=content_model,
        gemini_temperature=_parse_float("GEMINI_TEMPERATURE", 0.1, 0.0, 2.0),
        agent_max_iterations=_parse_int("AGENT_MAX_ITERATIONS", 12, min_value=2),
        agent_request_timeout=_parse_int("AGENT_REQUEST_TIMEOUT", 60, min_value=5),
        search_provider=(_get_env_or_secret("SEARCH_PROVIDER", "duckduckgo") or "duckduckgo").lower(),
        search_max_results=_parse_int("SEARCH_MAX_RESULTS", 5, min_value=1),
        tavily_api_key=_get_env_or_secret("TAVILY_API_KEY"),
        trace_log_path=_resolve_path(
            _get_env_or_secret("TRACE_LOG_PATH"),
            PROJECT_ROOT / "logs" / "agent_traces.jsonl",
        ),
        evaluation_dataset_path=_resolve_path(
            _get_env_or_secret("EVALUATION_DATASET_PATH"),
            PROJECT_ROOT / "evaluation" / "dataset.json",
        ),
        evaluation_results_dir=_resolve_path(
            _get_env_or_secret("EVALUATION_RESULTS_DIR"),
            PROJECT_ROOT / "evaluation" / "results",
        ),
    )


def redact_secrets(text: str, extra_secrets: list[str] | None = None) -> str:
    """Redact any configured API keys from strings before logging or display."""
    if not text:
        return text
    redacted = text
    candidates = [
        os.getenv("GEMINI_API_KEY") or "",
        os.getenv("TAVILY_API_KEY") or "",
        _read_streamlit_secret("GEMINI_API_KEY") or "",
        _read_streamlit_secret("TAVILY_API_KEY") or "",
    ]
    if extra_secrets:
        candidates.extend(extra_secrets)

    for secret in candidates:
        cleaned = secret.strip()
        if len(cleaned) >= 8 and cleaned in redacted:
            redacted = redacted.replace(cleaned, "[REDACTED]")
    return redacted
