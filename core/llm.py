"""Google Gemini LLM integration factory and diagnostics for AgentPilot AI."""

from __future__ import annotations

from typing import Any

from config.settings import DEFAULT_GEMINI_MODEL, Settings, get_settings, redact_secrets


class LLMConfigurationError(RuntimeError):
    """Raised when the Gemini LLM cannot be initialized due to missing or invalid config."""


def classify_gemini_error(exc: Exception, model_name: str | None = None) -> str:
    """Translate Gemini / LangChain / network errors into actionable messages.

    Never exposes API keys.
    """
    raw = redact_secrets(str(exc))
    lowered = raw.lower()
    model_hint = model_name or DEFAULT_GEMINI_MODEL

    if (
        "404" in lowered
        or "not found" in lowered
        or "no longer available" in lowered
        or "not supported for generatecontent" in lowered
    ):
        return (
            f"Model '{model_hint}' is unavailable for your Gemini API account (404). "
            f"Set GEMINI_MODEL={DEFAULT_GEMINI_MODEL} in your .env file and retry. "
            f"Details: {raw}"
        )
    if (
        "429" in lowered
        or "rate limit" in lowered
        or "resource_exhausted" in lowered
        or "quota" in lowered
    ):
        return (
            "Gemini API quota or rate limit exceeded (429). "
            f"Wait briefly or check billing/quota limits. Details: {raw}"
        )
    if (
        "api key" in lowered
        or "api_key_invalid" in lowered
        or "permission" in lowered
        or "401" in lowered
        or "403" in lowered
        or "unauthenticated" in lowered
    ):
        return (
            "Invalid or unauthorized GEMINI_API_KEY. Verify your key in .env "
            f"and ensure the Gemini API is enabled. Details: {raw}"
        )
    if "timeout" in lowered or "timed out" in lowered or "deadline" in lowered:
        return f"Request to Gemini API timed out. Try again or increase AGENT_REQUEST_TIMEOUT. Details: {raw}"
    if (
        "connection" in lowered
        or "dns" in lowered
        or "nodename" in lowered
        or "network" in lowered
        or "unreachable" in lowered
    ):
        return f"Network error while contacting Gemini API. Check your internet connection. Details: {raw}"
    return f"Gemini API execution error: {raw}"


def check_gemini_readiness(settings: Settings | None = None) -> tuple[bool, str]:
    """Verify whether Gemini credentials are configured without making a network call."""
    cfg = settings or get_settings()
    if not cfg.has_gemini_api_key:
        return (
            False,
            "GEMINI_API_KEY is not configured. Copy .env.example to .env and set your Google Gemini API key.",
        )
    if not cfg.gemini_model:
        return (
            False,
            f"GEMINI_MODEL is empty. Set GEMINI_MODEL={DEFAULT_GEMINI_MODEL} in your .env file.",
        )
    return True, f"Configured ({cfg.gemini_model}, temp={cfg.gemini_temperature})."


def create_gemini_llm(
    settings: Settings | None = None,
    model_override: str | None = None,
    temperature_override: float | None = None,
) -> Any:
    """Create and return a configured ChatGoogleGenerativeAI instance.

    Raises:
        LLMConfigurationError: If GEMINI_API_KEY is missing or initialization fails.
    """
    cfg = settings or get_settings()
    ready, message = check_gemini_readiness(cfg)
    if not ready:
        raise LLMConfigurationError(message)

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError as exc:
        raise LLMConfigurationError(
            "Package 'langchain-google-genai' is not installed. Run: pip install -r requirements.txt"
        ) from exc

    model_name = (model_override or cfg.gemini_model or DEFAULT_GEMINI_MODEL).strip()
    temperature = cfg.gemini_temperature if temperature_override is None else temperature_override

    try:
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=cfg.gemini_api_key.strip() if cfg.gemini_api_key else None,
            temperature=temperature,
            timeout=cfg.agent_request_timeout,
            max_retries=2,
        )
    except Exception as exc:
        raise LLMConfigurationError(classify_gemini_error(exc, model_name=model_name)) from exc


def extract_response_text(response: Any) -> str:
    """Safely normalize a LangChain/Gemini response object into plain text."""
    content = getattr(response, "content", response)
    if content is None:
        return ""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(p for p in parts if p).strip()
    return str(content).strip()


def check_model_modality_support(model_name: str, modality: str = "vision") -> tuple[bool, str]:
    """Check whether a configured Gemini model name supports the requested modality."""
    cleaned = (model_name or "").strip().lower()
    if not cleaned:
        return False, f"No Gemini model configured for {modality}."
    non_multimodal_markers = ("embedding", "text-embedding", "aqa", "imagen")
    if any(marker in cleaned for marker in non_multimodal_markers):
        return (
            False,
            f"Model '{model_name}' does not support multimodal {modality} understanding. "
            f"Use a Gemini Flash/Pro model such as '{DEFAULT_GEMINI_MODEL}'.",
        )
    if "gemini" in cleaned:
        return True, f"Model '{model_name}' supports {modality} inputs."
    return (
        False,
        f"Model '{model_name}' could not be verified for {modality} support. "
        f"Recommended: '{DEFAULT_GEMINI_MODEL}'.",
    )


def verify_gemini_connectivity(settings: Settings | None = None) -> tuple[bool, str]:
    """Perform a lightweight real API ping against the configured Gemini model."""
    cfg = settings or get_settings()
    try:
        llm = create_gemini_llm(cfg)
        response = llm.invoke("Respond with exactly: OK")
        text = extract_response_text(response)
        return True, f"Connected to {cfg.gemini_model} (response: '{text[:24] or 'OK'}')."
    except Exception as exc:
        return False, classify_gemini_error(exc, model_name=cfg.gemini_model)
