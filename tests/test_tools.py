"""Unit tests for the Web Search tool and configuration safeguards."""

from __future__ import annotations

from config.settings import Settings, redact_secrets
from core.schemas import SearchResultItem, WebSearchResponse
from tools.web_search import create_web_search_tool, run_web_search


def test_empty_query_returns_validation_error() -> None:
    resp = run_web_search("   ")
    assert not resp.ok
    assert resp.error is not None
    assert "empty" in resp.error.lower()


def test_custom_search_backend_formats_sources() -> None:
    def fake_backend(query: str, max_results: int = 5) -> WebSearchResponse:
        return WebSearchResponse(
            query=query,
            provider="fake",
            ok=True,
            results=[
                SearchResultItem(
                    title="Example Result",
                    url="https://example.org/item",
                    snippet="Sample factual snippet.",
                    source="fake",
                )
            ],
        )

    tool = create_web_search_tool(backend=fake_backend)
    output = tool.invoke({"query": "test query", "max_results": 3})
    assert "Example Result" in output
    assert "https://example.org/item" in output
    assert "Sample factual snippet." in output


def test_search_backend_exception_handled_gracefully() -> None:
    def broken_backend(query: str, max_results: int = 5) -> WebSearchResponse:
        raise RuntimeError("Simulated DNS failure")

    resp = run_web_search("anything", backend=broken_backend)
    assert not resp.ok
    assert "Simulated DNS failure" in (resp.error or "")


def test_secret_redaction_and_placeholder_detection() -> None:
    cfg = Settings(gemini_api_key="your_gemini_api_key_here")
    assert not cfg.has_gemini_api_key

    cfg_real = Settings(gemini_api_key="AIzaSyFakeSecretValue12345")
    assert cfg_real.has_gemini_api_key
    assert "[REDACTED]" in redact_secrets(
        "Error with key AIzaSyFakeSecretValue12345",
        extra_secrets=["AIzaSyFakeSecretValue12345"],
    )
    assert "AIzaSyFakeSecretValue12345" not in str(cfg_real.safe_summary())
