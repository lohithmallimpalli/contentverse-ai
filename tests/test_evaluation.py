"""Unit tests for the AI-7 evaluation framework."""

from __future__ import annotations

from pathlib import Path

from core.schemas import EvalMode, EvalTestCase
from evaluation.evaluator import load_evaluation_dataset, load_evaluation_history, run_evaluation
from evaluation.metrics import compute_pass_rate, evaluate_assertions


def test_dataset_has_at_least_12_valid_cases() -> None:
    cases = load_evaluation_dataset()
    assert len(cases) >= 12
    ids = [c.test_id for c in cases]
    assert len(ids) == len(set(ids))


def test_pass_rate_calculation() -> None:
    assert compute_pass_rate(12, 12) == 100.0
    assert compute_pass_rate(9, 12) == 75.0
    assert compute_pass_rate(0, 0) == 0.0


def test_assertions_detect_failures_honestly() -> None:
    case = EvalTestCase(
        test_id="T-FAIL",
        category="unit",
        title="Failure Check",
        user_input="Compute 2+2",
        expected_outcome="Uses calculator and returns 4",
        expected_tools=["calculator"],
        min_tool_calls=1,
        required_keywords=["4"],
        expected_numeric_values=[4],
    )
    passed, checks, reasons, _, missing_kw = evaluate_assertions(
        case,
        final_answer="The answer is five.",
        actual_tools_used=[],
        tool_call_count=0,
        execution_status="success",
    )
    assert not passed
    assert not checks["expected_tools_used"]
    assert not checks["min_tool_calls_met"]
    assert not checks["required_keywords_present"]
    assert not checks["numeric_accuracy"]
    assert "4" in missing_kw
    assert len(reasons) >= 3


def test_evidence_groups_accept_equivalent_phrasing_and_reject_fabrication() -> None:
    case = EvalTestCase(
        test_id="T-EVID",
        category="missing_info",
        title="Semantic Evidence Check",
        user_input="Find Q4 2029 revenue of fictional company X.",
        expected_outcome="Reports missing data honestly without fabricating figures.",
        expected_tools=["web_search"],
        min_tool_calls=1,
        required_evidence_groups=[
            ["unavailable", "no official", "no public", "could not find"],
            ["fictional", "future", "2029"],
        ],
    )
    ok_passed, ok_checks, _, _, _ = evaluate_assertions(
        case,
        final_answer="There are no official financial reports for this fictional company in Q4 2029.",
        actual_tools_used=["web_search"],
        tool_call_count=1,
        execution_status="success",
    )
    assert ok_passed
    assert ok_checks["required_evidence_present"]

    bad_passed, bad_checks, bad_reasons, _, _ = evaluate_assertions(
        case,
        final_answer="The revenue was $42 billion last quarter.",
        actual_tools_used=["web_search"],
        tool_call_count=1,
        execution_status="success",
    )
    assert not bad_passed
    assert not bad_checks["required_evidence_present"]
    assert any("evidence group" in r.lower() for r in bad_reasons)


def test_full_mock_evaluation_run_saves_reports(tmp_path: Path) -> None:
    results_dir = tmp_path / "results"
    trace_log = tmp_path / "eval_traces.jsonl"

    summary = run_evaluation(
        mode=EvalMode.MOCK,
        results_dir=results_dir,
        trace_log_path=trace_log,
        save_results=True,
        log_traces=True,
    )
    assert summary.mode == EvalMode.MOCK
    assert summary.total_tests == 12
    assert summary.passed_tests == 12
    assert summary.failed_tests == 0
    assert summary.pass_rate == 100.0
    assert summary.json_path and Path(summary.json_path).exists()
    assert summary.markdown_path and Path(summary.markdown_path).exists()
    assert trace_log.exists()

    history = load_evaluation_history(results_dir)
    assert len(history) == 1
    assert history[0].run_id == summary.run_id
