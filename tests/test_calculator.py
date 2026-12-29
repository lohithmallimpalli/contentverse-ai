"""Unit tests for the safe AST-based calculator tool."""

from __future__ import annotations

import pytest

from tools.calculator import calculate_expression, create_calculator_tool


def test_basic_arithmetic() -> None:
    assert calculate_expression("2 + 3 * 4").result == 14
    assert calculate_expression("1428627663 - 1425671352").result == 2956311
    assert calculate_expression("(125 * 48) / 15 + sqrt(225)").result == 415.0
    assert calculate_expression("10 % 3").result == 1


def test_percentage_and_average_helpers() -> None:
    assert calculate_expression("percentage(25, 200)").result == pytest.approx(12.5)
    assert calculate_expression("percentage_change(240, 300)").result == pytest.approx(25.0)
    assert calculate_expression("average(120, 145, 135, 160)").result == pytest.approx(140.0)
    assert calculate_expression("median(10, 50, 20)").result == pytest.approx(20.0)
    assert calculate_expression("difference(8848.86, 8611)").result == pytest.approx(237.86)


def test_division_by_zero() -> None:
    res = calculate_expression("450 / 0")
    assert not res.ok
    assert res.error is not None
    assert "zero" in res.error.lower()

    pct_zero = calculate_expression("percentage(10, 0)")
    assert not pct_zero.ok
    assert "zero" in (pct_zero.error or "").lower()


def test_blocks_unsafe_code_execution() -> None:
    malicious_inputs = [
        "__import__('os').system('echo hacked')",
        "open('/etc/passwd').read()",
        "eval('1+1')",
        "exec('x=1')",
        "().__class__.__base__.__subclasses__()",
        "10 ** 999999",
    ]
    for expr in malicious_inputs:
        res = calculate_expression(expr)
        assert not res.ok, f"Unsafe expression was unexpectedly allowed: {expr}"


def test_empty_and_invalid_syntax() -> None:
    assert not calculate_expression("").ok
    assert not calculate_expression("   ").ok
    assert not calculate_expression("2 + * 3").ok
    assert not calculate_expression("unknown_var + 5").ok


def test_langchain_tool_wrapper() -> None:
    tool = create_calculator_tool()
    output = tool.invoke({"expression": "average(10, 20, 30)"})
    assert "20" in output
    assert "succeeded" in output.lower()

    err_output = tool.invoke({"expression": "1 / 0"})
    assert "error" in err_output.lower()
    assert "zero" in err_output.lower()
