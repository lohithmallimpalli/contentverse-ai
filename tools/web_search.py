"""Web Search tool supporting DuckDuckGo (default) and optional Tavily."""

from __future__ import annotations

from typing import Callable

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from config.settings import Settings, get_settings, redact_secrets
from core.schemas import SearchResultItem, WebSearchResponse

SearchBackendFn = Callable[[str, int], WebSearchResponse]


def _search_duckduckgo(query: str, max_results: int = 5) -> WebSearchResponse:
    """Execute a live web search using DDGS (with legacy duckduckgo_search fallback)."""
    ddgs_cls = None
    try:
        from ddgs import DDGS as _DDGS
        ddgs_cls = _DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS as _DDGS
            ddgs_cls = _DDGS
        except ImportError:
            return WebSearchResponse(
                query=query,
                provider="duckduckgo",
                ok=False,
                error="Package 'ddgs' is not installed. Run: pip install -r requirements.txt",
            )

    try:
        items: list[SearchResultItem] = []
        with ddgs_cls(timeout=15) as ddgs:
            raw_results = list(ddgs.text(query, max_results=max_results) or [])
        for entry in raw_results:
            title = str(entry.get("title") or "").strip()
            url = str(entry.get("href") or entry.get("url") or "").strip()
            snippet = str(entry.get("body") or entry.get("snippet") or "").strip()
            if title or snippet or url:
                items.append(
                    SearchResultItem(
                        title=title,
                        url=url,
                        snippet=snippet,
                        source="duckduckgo",
                    )
                )
        return WebSearchResponse(query=query, provider="duckduckgo", ok=True, results=items)
    except Exception as exc:
        return WebSearchResponse(
            query=query,
            provider="duckduckgo",
            ok=False,
            error=redact_secrets(f"DuckDuckGo search failed: {exc}"),
        )


def _search_tavily(query: str, max_results: int = 5, api_key: str | None = None) -> WebSearchResponse:
    """Execute a live web search using Tavily when configured."""
    if not api_key or not api_key.strip():
        return WebSearchResponse(
            query=query,
            provider="tavily",
            ok=False,
            error="TAVILY_API_KEY is not configured.",
        )
    try:
        from tavily import TavilyClient
    except ImportError:
        return WebSearchResponse(
            query=query,
            provider="tavily",
            ok=False,
            error="Package 'tavily-python' is not installed. Run: pip install -r requirements.txt",
        )

    try:
        client = TavilyClient(api_key=api_key.strip())
        response = client.search(query=query, max_results=max_results)
        raw_results = response.get("results", []) if isinstance(response, dict) else []
        items: list[SearchResultItem] = []
        for entry in raw_results:
            items.append(
                SearchResultItem(
                    title=str(entry.get("title") or "").strip(),
                    url=str(entry.get("url") or "").strip(),
                    snippet=str(entry.get("content") or "").strip(),
                    source="tavily",
                )
            )
        return WebSearchResponse(query=query, provider="tavily", ok=True, results=items)
    except Exception as exc:
        return WebSearchResponse(
            query=query,
            provider="tavily",
            ok=False,
            error=redact_secrets(f"Tavily search failed: {exc}", [api_key]),
        )


def run_web_search(
    query: str,
    max_results: int | None = None,
    settings: Settings | None = None,
    backend: SearchBackendFn | None = None,
) -> WebSearchResponse:
    """Validate input and execute a web search through the configured backend."""
    cleaned = (query or "").strip()
    if not cleaned:
        return WebSearchResponse(
            query=cleaned,
            provider="validation",
            ok=False,
            error="Search query cannot be empty.",
        )

    cfg = settings or get_settings()
    limit = max(1, min(10, max_results if max_results is not None else cfg.search_max_results))

    if backend is not None:
        try:
            return backend(cleaned, limit)
        except Exception as exc:
            return WebSearchResponse(
                query=cleaned,
                provider="custom",
                ok=False,
                error=redact_secrets(f"Search backend error: {exc}"),
            )

    if cfg.search_provider == "tavily" and cfg.has_tavily_api_key:
        return _search_tavily(cleaned, max_results=limit, api_key=cfg.tavily_api_key)

    return _search_duckduckgo(cleaned, max_results=limit)


class WebSearchInput(BaseModel):
    """Input schema for the web_search LangChain tool."""

    query: str = Field(
        ...,
        description="Concise, specific search query to look up current factual information on the web.",
    )
    max_results: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Maximum number of search results to return (1-10).",
    )


def create_web_search_tool(
    settings: Settings | None = None,
    backend: SearchBackendFn | None = None,
) -> StructuredTool:
    """Create the LangChain StructuredTool wrapping the web search service."""

    def _run_search(query: str, max_results: int = 5) -> str:
        response = run_web_search(
            query=query,
            max_results=max_results,
            settings=settings,
            backend=backend,
        )
        return response.to_agent_text()

    return StructuredTool.from_function(
        func=_run_search,
        name="web_search",
        description=(
            "Search the internet for current facts, statistics, comparisons, news, and source URLs. "
            "Use specific, focused queries (call separately for different subjects when comparing)."
        ),
        args_schema=WebSearchInput,
    )
