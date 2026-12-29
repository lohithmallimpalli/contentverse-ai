"""Pydantic schemas for AgentPilot AI executions, traces, tools, and evaluations."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


class ExecutionStatus(str, Enum):
    """Overall status of an agent execution."""

    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"
    TIMEOUT = "timeout"
    MAX_ITERATIONS = "max_iterations"


class ToolStatus(str, Enum):
    """Status of a single tool invocation."""

    SUCCESS = "success"
    ERROR = "error"


class EvalMode(str, Enum):
    """Evaluation execution mode."""

    MOCK = "mock"
    INTEGRATION = "integration"


class SearchResultItem(BaseModel):
    """A single normalized web search result."""

    title: str = ""
    url: str = ""
    snippet: str = ""
    source: str = ""


class WebSearchResponse(BaseModel):
    """Structured response from the web search tool."""

    query: str
    provider: str
    ok: bool
    results: list[SearchResultItem] = Field(default_factory=list)
    error: str | None = None

    def to_agent_text(self) -> str:
        """Render search results into a concise, source-attributed text block for the LLM."""
        if not self.ok:
            return f"Search error ({self.provider}) for query '{self.query}': {self.error or 'Unknown error'}"
        if not self.results:
            return f"No relevant search results found ({self.provider}) for query: '{self.query}'."

        lines = [f"Search results for '{self.query}' (provider: {self.provider}):"]
        for idx, item in enumerate(self.results, start=1):
            lines.append(f"[{idx}] Title: {item.title or 'Untitled'}")
            if item.url:
                lines.append(f"    URL: {item.url}")
            if item.snippet:
                lines.append(f"    Snippet: {item.snippet}")
        return "\n".join(lines)


class CalculatorResponse(BaseModel):
    """Structured response from the safe mathematical calculator tool."""

    expression: str
    ok: bool
    result: float | int | None = None
    formatted_result: str | None = None
    error: str | None = None

    def to_agent_text(self) -> str:
        """Render calculation result cleanly for the LLM."""
        if not self.ok:
            return f"Calculation error for '{self.expression}': {self.error or 'Invalid expression'}"
        return f"Calculation succeeded: {self.expression} = {self.formatted_result}"


class ToolTraceEvent(BaseModel):
    """Observable execution trace event persisted to JSONL.

    Stores concise action summaries and observable tool events rather than
    hidden chain-of-thought.
    """

    execution_id: str
    timestamp: str = Field(default_factory=utc_now_iso)
    step_number: int = 1
    user_task: str
    agent_action: str
    tool_name: str
    tool_input: dict[str, Any] | str
    tool_output: str
    selection_reason: str
    status: ToolStatus
    error_message: str | None = None
    duration_ms: float | None = None
    mode: str = "live"
    task_type: str = "agent"


class AgentExecutionResult(BaseModel):
    """Complete result returned by a single AgentPilot AI task execution."""

    execution_id: str
    timestamp: str = Field(default_factory=utc_now_iso)
    user_task: str
    final_answer: str
    status: ExecutionStatus
    tool_calls: list[ToolTraceEvent] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    sources: list[dict[str, str]] = Field(default_factory=list)
    iterations: int = 0
    duration_ms: float = 0.0
    error_message: str | None = None
    mode: str = "live"
    model_name: str | None = None
    action_summaries: list[str] = Field(default_factory=list)


class EvalTestCase(BaseModel):
    """Definition of a single evaluation benchmark case."""

    test_id: str
    category: str
    title: str
    user_input: str
    expected_outcome: str
    expected_tools: list[str] = Field(default_factory=list)
    min_tool_calls: int = 0
    required_keywords: list[str] = Field(default_factory=list)
    required_evidence_groups: list[list[str]] = Field(default_factory=list)
    forbidden_keywords: list[str] = Field(default_factory=list)
    expected_numeric_values: list[float] = Field(default_factory=list)
    numeric_tolerance: float = 0.05
    expect_error_handling: bool = False
    allow_missing_tools_on_error: bool = False
    scenario_type: str = "general"
    mock_search_map: dict[str, list[dict[str, str]]] = Field(default_factory=dict)
    mock_simulate_search_failure: bool = False


class EvalCaseResult(BaseModel):
    """Measured evaluation result for a single test case."""

    test_id: str
    category: str
    title: str
    user_input: str
    expected_outcome: str
    expected_tools: list[str]
    actual_tools_used: list[str] = Field(default_factory=list)
    tool_call_count: int = 0
    required_keywords: list[str] = Field(default_factory=list)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    actual_result: str = ""
    execution_id: str = ""
    execution_status: str = ""
    passed: bool = False
    checks: dict[str, bool] = Field(default_factory=dict)
    failure_reasons: list[str] = Field(default_factory=list)
    duration_ms: float = 0.0
    mode: EvalMode = EvalMode.MOCK


class EvalRunSummary(BaseModel):
    """Aggregated evaluation report for a full benchmark run."""

    run_id: str
    timestamp: str = Field(default_factory=utc_now_iso)
    mode: EvalMode
    model_name: str
    total_tests: int
    passed_tests: int
    failed_tests: int
    pass_rate: float
    category_breakdown: dict[str, dict[str, Any]] = Field(default_factory=dict)
    failure_patterns: list[str] = Field(default_factory=list)
    known_limitations: list[str] = Field(default_factory=list)
    results: list[EvalCaseResult] = Field(default_factory=list)
    json_path: str | None = None
    markdown_path: str | None = None
