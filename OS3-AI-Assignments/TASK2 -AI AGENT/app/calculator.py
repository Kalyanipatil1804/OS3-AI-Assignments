"""
calculator.py
--------------
Implements the Calculator tool.

Supports: addition, subtraction, multiplication, division,
percentage, square root, and power.

Design:
- We do NOT use Python's raw eval() on arbitrary text (unsafe).
- Instead we use a restricted AST-based evaluator that only allows
  numbers and a whitelist of math operators/functions.
"""

import ast
import math
import operator
from typing import Union

from app.logger import get_logger

logger = get_logger(__name__)


class CalculatorError(Exception):
    """Raised when the calculator cannot safely evaluate an expression."""
    pass


class Calculator:
    """A safe calculator that evaluates arithmetic expressions from text."""

    # Whitelisted binary operators
    _BIN_OPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
    }

    # Whitelisted unary operators (e.g. -5)
    _UNARY_OPS = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    # Whitelisted function calls, e.g. sqrt(16)
    _FUNCTIONS = {
        "sqrt": math.sqrt,
        "power": math.pow,
        "abs": abs,
    }

    def _eval_node(self, node: ast.AST) -> Union[int, float]:
        """Recursively evaluate a parsed AST node, allowing only safe operations."""
        if isinstance(node, ast.Constant):  # numbers
            if isinstance(node.value, (int, float)):
                return node.value
            raise CalculatorError("Invalid mathematical expression.")

        if isinstance(node, ast.BinOp) and type(node.op) in self._BIN_OPS:
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            try:
                return self._BIN_OPS[type(node.op)](left, right)
            except ZeroDivisionError:
                raise CalculatorError("Division by zero is not allowed.")

        if isinstance(node, ast.UnaryOp) and type(node.op) in self._UNARY_OPS:
            operand = self._eval_node(node.operand)
            return self._UNARY_OPS[type(node.op)](operand)

        if isinstance(node, ast.Call):
            func_name = getattr(node.func, "id", None)
            if func_name not in self._FUNCTIONS:
                raise CalculatorError("Invalid mathematical expression.")
            args = [self._eval_node(arg) for arg in node.args]
            return self._FUNCTIONS[func_name](*args)

        raise CalculatorError("Invalid mathematical expression.")

    def evaluate(self, expression: str) -> Union[int, float]:
        """
        Safely evaluate a math expression string, e.g. "45 * 78" or "sqrt(16)".

        Raises:
            CalculatorError: if the expression is invalid or unsafe.
        """
        try:
            tree = ast.parse(expression, mode="eval")
            result = self._eval_node(tree.body)
            return result
        except CalculatorError:
            raise
        except Exception as exc:
            logger.error("Calculator failed to evaluate '%s': %s", expression, exc)
            raise CalculatorError("Invalid mathematical expression.")

    def percentage(self, part: float, whole: float) -> float:
        """Compute what percentage `part` is of `whole`, e.g. 25% of 640."""
        return (part / 100) * whole
