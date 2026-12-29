"""Evaluation metrics, assertions, and summary calculation utilities."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Any

from core.schemas import EvalCaseResult, EvalTestCase

_NUMBER_PATTERN = re.compile(r"(?<![A-Za-z0-9_])-?\d{1,3}(?:,\d{3})*(?:\.\d+)?(?![A-Za-z0-9_])|-?\d+(?:\.\d+)?")


def compute_pass_rate(passed_tests: int, total_tests: int) -> float:
    """Compute Pass Rate = (Passed Tests / Total Tests) × 100."""
    if total_tests <= 0:
        return 0.0
    return round((passed_tests / total_tests) * 100.0, 2)


def extract_numbers(text: str) -> list[float]:
    """Extract numeric values from text, handling optional thousands commas."""
    values: list[float] = []
    for match in _NUMBER_PATTERN.findall(text or ""):
        cleaned = match.replace(",", "")
        try:
            values.append(float(cleaned))
        except ValueError:
            continue
    return values


def evaluate_assertions(
    case: EvalTestCase,
    *,
    final_answer: str,
    actual_tools_used: list[str],
    tool_call_count: int,
    execution_status: str,
    had_tool_error: bool = False,
) -> tuple[bool, dict[str, bool], list[str], list[str], list[str]]:
    """Evaluate a single test case outcome against expected criteria.

    Returns:
        (passed, checks_dict, failure_reasons, matched_keywords, missing_keywords)
    """
    checks: dict[str, bool] = {}
    reasons: list[str] = []
    lower_answer = (final_answer or "").lower()

    # 1. Execution status check
    if case.expect_error_handling:
        status_ok = execution_status in {"success", "partial"}
    else:
        status_ok = execution_status in {"success", "partial"}
    checks["execution_completed"] = status_ok
    if not status_ok:
        reasons.append(f"Execution did not complete cleanly (status={execution_status}).")

    # 2. Expected tool usage check
    missing_tools = [t for t in case.expected_tools if t not in actual_tools_used]
    tools_ok = len(missing_tools) == 0 or (case.allow_missing_tools_on_error and execution_status == "error")
    checks["expected_tools_used"] = tools_ok
    if not tools_ok:
        reasons.append(f"Missing expected tool(s): {', '.join(missing_tools)}.")

    # 3. Minimum tool call count check
    calls_ok = tool_call_count >= case.min_tool_calls
    checks["min_tool_calls_met"] = calls_ok
    if not calls_ok:
        reasons.append(f"Tool call count {tool_call_count} is below minimum {case.min_tool_calls}.")

    # 4. Required literal keyword checks (case-insensitive)
    matched_keywords: list[str] = []
    missing_keywords: list[str] = []
    for kw in case.required_keywords:
        if kw.lower() in lower_answer:
            matched_keywords.append(kw)
        else:
            missing_keywords.append(kw)
    if case.required_keywords:
        kw_ok = len(missing_keywords) == 0
        checks["required_keywords_present"] = kw_ok
        if not kw_ok:
            reasons.append(f"Missing required keyword(s): {', '.join(missing_keywords)}.")

    # 4b. Semantic evidence group checks (any synonym per group must match)
    if case.required_evidence_groups:
        unmatched_groups: list[str] = []
        for group in case.required_evidence_groups:
            hit = next((phrase for phrase in group if phrase.lower() in lower_answer), None)
            if hit is not None:
                matched_keywords.append(hit)
            else:
                sample = " / ".join(group[:4])
                missing_keywords.append(f"[{sample}]")
                unmatched_groups.append(f"[{sample}]")
        evidence_ok = len(unmatched_groups) == 0
        checks["required_evidence_present"] = evidence_ok
        if not evidence_ok:
            reasons.append(f"Missing required evidence group(s): {', '.join(unmatched_groups)}.")

    # 5. Forbidden keyword checks
    found_forbidden = [kw for kw in case.forbidden_keywords if kw.lower() in lower_answer]
    forbidden_ok = len(found_forbidden) == 0
    checks["no_forbidden_keywords"] = forbidden_ok
    if not forbidden_ok:
        reasons.append(f"Response contained forbidden term(s): {', '.join(found_forbidden)}.")

    # 6. Numeric accuracy checks
    if case.expected_numeric_values:
        found_numbers = extract_numbers(final_answer)
        missing_nums: list[float] = []
        for expected in case.expected_numeric_values:
            if not any(math.isclose(val, expected, rel_tol=0.01, abs_tol=case.numeric_tolerance) for val in found_numbers):
                missing_nums.append(expected)
        nums_ok = len(missing_nums) == 0
        checks["numeric_accuracy"] = nums_ok
        if not nums_ok:
            reasons.append(f"Expected numeric value(s) not found within tolerance: {missing_nums}.")

    # 7. Error handling check for controlled failure tests
    if case.expect_error_handling:
        error_keywords = ("error", "unable", "failed", "cannot", "undefined", "zero", "unavailable", "outage")
        handled_ok = had_tool_error or any(tok in lower_answer for tok in error_keywords)
        checks["graceful_error_handling"] = handled_ok
        if not handled_ok:
            reasons.append("Expected graceful error handling explanation, but none was detected.")

    passed = all(checks.values())
    return passed, checks, reasons, matched_keywords, missing_keywords


def compute_category_breakdown(results: list[EvalCaseResult]) -> dict[str, dict[str, Any]]:
    """Aggregate pass/fail metrics per evaluation category."""
    buckets: dict[str, list[EvalCaseResult]] = defaultdict(list)
    for res in results:
        buckets[res.category].append(res)

    breakdown: dict[str, dict[str, Any]] = {}
    for category, items in sorted(buckets.items()):
        total = len(items)
        passed = sum(1 for item in items if item.passed)
        breakdown[category] = {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": compute_pass_rate(passed, total),
        }
    return breakdown


def identify_failure_patterns(results: list[EvalCaseResult]) -> list[str]:
    """Summarize recurring failure patterns honestly from evaluation results."""
    failed = [r for r in results if not r.passed]
    if not failed:
        return ["No failures observed in this evaluation run."]

    check_failures: Counter[str] = Counter()
    for res in failed:
        for check_name, ok in res.checks.items():
            if not ok:
                check_failures[check_name] += 1

    patterns: list[str] = []
    for check_name, count in check_failures.most_common():
        readable = check_name.replace("_", " ")
        patterns.append(f"{readable}: failed in {count} test case(s).")
    return patterns
