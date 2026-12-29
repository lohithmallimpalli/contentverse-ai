"""Safe AST-based mathematical calculator tool for AgentPilot AI.

Never uses unrestricted eval(). Only explicitly allowlisted arithmetic operators,
mathematical functions, and constants are permitted.
"""

from __future__ import annotations

import ast
import math
import operator
import statistics
from typing import Any, Callable

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from core.schemas import CalculatorResponse

MAX_EXPRESSION_LENGTH = 500
MAX_EXPONENT_ABS = 1000
MAX_AST_NODES = 120


def _safe_average(*args: float) -> float:
    """Compute arithmetic mean of one or more numbers (or a single iterable)."""
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        values = list(args[0])
    else:
        values = list(args)
    if not values:
        raise ValueError("average() requires at least one numeric value.")
    return float(statistics.fmean(values))


def _safe_median(*args: float) -> float:
    """Compute median of one or more numbers."""
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        values = list(args[0])
    else:
        values = list(args)
    if not values:
        raise ValueError("median() requires at least one numeric value.")
    return float(statistics.median(values))


def _safe_sum(*args: float) -> float:
    """Compute sum of numeric arguments."""
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        values = list(args[0])
    else:
        values = list(args)
    if not values:
        raise ValueError("sum() requires at least one numeric value.")
    return float(sum(values))


def _safe_percentage(part: float, whole: float) -> float:
    """Compute (part / whole) * 100."""
    if whole == 0:
        raise ZeroDivisionError("Cannot calculate percentage with a denominator (whole) of zero.")
    return (part / whole) * 100.0


def _safe_percentage_change(old_value: float, new_value: float) -> float:
    """Compute ((new_value - old_value) / old_value) * 100."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot calculate percentage change from a baseline (old_value) of zero.")
    return ((new_value - old_value) / old_value) * 100.0


def _safe_pow(base: float, exp: float) -> float:
    """Exponentiation with exponent bounds to avoid resource exhaustion."""
    if abs(exp) > MAX_EXPONENT_ABS:
        raise ValueError(f"Exponent {exp} exceeds safe limit of ±{MAX_EXPONENT_ABS}.")
    if base == 0 and exp < 0:
        raise ZeroDivisionError("Cannot raise zero to a negative power.")
    result = operator.pow(base, exp)
    if isinstance(result, complex):
        raise ValueError("Complex numbers are not supported by the calculator.")
    return float(result)


_BINARY_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: _safe_pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_FUNCTIONS: dict[str, Callable[..., float | int]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": _safe_sum,
    "pow": _safe_pow,
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "avg": _safe_average,
    "average": _safe_average,
    "mean": _safe_average,
    "median": _safe_median,
    "pct": _safe_percentage,
    "percentage": _safe_percentage,
    "pct_change": _safe_percentage_change,
    "percentage_change": _safe_percentage_change,
    "diff": lambda a, b: a - b,
    "difference": lambda a, b: a - b,
}

_SAFE_CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}


def _to_number(val: Any) -> float | int:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"Expected a numeric value, got {type(val).__name__}.")
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        raise ValueError("Result is not a finite number (NaN or Infinity).")
    return val


def _eval_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError(f"Unsupported literal value: {node.value!r}")
        return _to_number(node.value)

    if isinstance(node, ast.Name):
        if node.id in _SAFE_CONSTANTS:
            return _SAFE_CONSTANTS[node.id]
        raise ValueError(f"Unknown or disallowed identifier: '{node.id}'.")

    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
        return _to_number(op_fn(_eval_node(node.operand)))

    if isinstance(node, ast.BinOp):
        op_fn = _BINARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"Unsupported binary operator: {type(node.op).__name__}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
            raise ZeroDivisionError("Division by zero is not allowed.")
        return _to_number(op_fn(left, right))

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only direct calls to approved mathematical functions are allowed.")
        if node.keywords:
            raise ValueError("Keyword arguments are not supported in calculator expressions.")
        fn_name = node.func.id
        fn = _SAFE_FUNCTIONS.get(fn_name)
        if fn is None:
            allowed = ", ".join(sorted(_SAFE_FUNCTIONS.keys()))
            raise ValueError(f"Function '{fn_name}' is not allowed. Supported functions: {allowed}.")
        args = [_eval_node(arg) for arg in node.args]
        try:
            raw_result = fn(*args)
        except TypeError as exc:
            raise ValueError(f"Invalid arguments for '{fn_name}': {exc}") from exc
        return _to_number(raw_result)

    raise ValueError(f"Unsupported expression syntax: {type(node).__name__}.")


def format_numeric_result(value: float | int) -> str:
    """Format numeric results cleanly without unnecessary trailing zeros."""
    if isinstance(value, int):
        return f"{value:,}"
    if float(value).is_integer() and abs(value) < 1e15:
        return f"{int(value):,}"
    if abs(value) >= 1e12 or (0 < abs(value) < 1e-6):
        return f"{value:.6e}"
    return f"{round(value, 6):,.6f}".rstrip("0").rstrip(".")


def calculate_expression(expression: str) -> CalculatorResponse:
    """Safely evaluate a mathematical expression using Python's AST module."""
    raw = (expression or "").strip()
    if not raw:
        return CalculatorResponse(
            expression=raw,
            ok=False,
            error="Expression cannot be empty. Provide a valid mathematical expression such as '1428627663 - 1425671352' or 'average(10, 20, 30)'.",
        )
    if len(raw) > MAX_EXPRESSION_LENGTH:
        return CalculatorResponse(
            expression=raw[:60] + "...",
            ok=False,
            error=f"Expression exceeds maximum allowed length of {MAX_EXPRESSION_LENGTH} characters.",
        )

    # Support friendly unicode operators
    normalized = raw.replace("×", "*").replace("÷", "/").replace("−", "-")

    try:
        parsed = ast.parse(normalized, mode="eval")
    except SyntaxError as exc:
        return CalculatorResponse(
            expression=raw,
            ok=False,
            error=f"Invalid mathematical syntax: {exc.msg}",
        )

    node_count = sum(1 for _ in ast.walk(parsed))
    if node_count > MAX_AST_NODES:
        return CalculatorResponse(
            expression=raw,
            ok=False,
            error=f"Expression is too complex ({node_count} AST nodes; max {MAX_AST_NODES}).",
        )

    try:
        value = _eval_node(parsed)
        return CalculatorResponse(
            expression=raw,
            ok=True,
            result=value,
            formatted_result=format_numeric_result(value),
        )
    except ZeroDivisionError as exc:
        return CalculatorResponse(expression=raw, ok=False, error=str(exc) or "Division by zero.")
    except OverflowError:
        return CalculatorResponse(expression=raw, ok=False, error="Calculation resulted in numeric overflow.")
    except ValueError as exc:
        return CalculatorResponse(expression=raw, ok=False, error=str(exc))
    except Exception as exc:
        return CalculatorResponse(expression=raw, ok=False, error=f"Calculation failed: {exc}")


class CalculatorInput(BaseModel):
    """Input schema for the calculator LangChain tool."""

    expression: str = Field(
        ...,
        description=(
            "A safe mathematical expression to evaluate (do NOT include thousands commas in numbers). "
            "Supports +, -, *, /, //, %, **, parentheses, constants (pi, e), and functions: "
            "abs, round, min, max, sum, pow, sqrt, log, log10, exp, floor, ceil, "
            "average/avg/mean, median, percentage(part, whole), percentage_change(old, new), difference(a, b). "
            "Examples: '1428627663 - 1425671352', 'percentage(25, 200)', 'average(12, 18, 24)'."
        ),
    )


def create_calculator_tool() -> StructuredTool:
    """Create the LangChain StructuredTool wrapping the safe AST calculator."""

    def _run_calculator(expression: str) -> str:
        response = calculate_expression(expression)
        return response.to_agent_text()

    return StructuredTool.from_function(
        func=_run_calculator,
        name="calculator",
        description=(
            "Evaluate mathematical expressions accurately without mental arithmetic. "
            "Supports arithmetic (+, -, *, /, //, %, **), percentages, percentage change, "
            "averages, medians, differences, roots, logarithms, and rounding. "
            "Pass plain numbers without commas (e.g., '1428627663 - 1425671352')."
        ),
        args_schema=CalculatorInput,
    )
