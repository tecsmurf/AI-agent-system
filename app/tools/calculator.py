"""
CalculatorTool — Demonstrates tool extensibility.

Safely evaluates mathematical expressions.
"""

from __future__ import annotations

import ast
import operator
import logging

logger = logging.getLogger("agent.tools.calculator")

# Supported operators for safe evaluation
SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
    ast.USub: operator.neg,
}


def _safe_eval(node):
    """Recursively evaluate an AST node with only arithmetic operations."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    elif isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in SAFE_OPERATORS:
            raise ValueError(f"Unsupported operation: {op_type.__name__}")
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        return SAFE_OPERATORS[op_type](left, right)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_safe_eval(node.operand)
    else:
        raise ValueError(f"Unsupported expression: {ast.dump(node)}")


def calculate(query: str) -> str:
    """
    Safely evaluate a mathematical expression.

    Supports: +, -, *, /, **, %, //
    Does NOT use eval() — uses AST parsing for safety.
    """
    # Strip common prefixes
    expr = query
    for prefix in ["calculate", "calc", "compute", "math", "solve"]:
        if expr.lower().startswith(prefix):
            expr = expr[len(prefix):].strip()

    if not expr:
        return "Please provide a mathematical expression to evaluate."

    try:
        tree = ast.parse(expr, mode="eval")
        result = _safe_eval(tree.body)
        formatted = f"{expr} = {result}"
        logger.info(f"Calculated: {formatted}")
        return formatted
    except (ValueError, SyntaxError, ZeroDivisionError) as e:
        logger.warning(f"Calculation failed: {e}")
        return f"Could not evaluate '{expr}': {e}"
