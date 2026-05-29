"""
Tests for the Calculator tool.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.tools.calculator import calculate


class TestCalculator:
    """Test suite for the Calculator tool."""

    def test_basic_addition(self):
        result = calculate("calculate 2 + 3")
        assert "5" in result

    def test_multiplication(self):
        result = calculate("25 * 4")
        assert "100" in result

    def test_complex_expression(self):
        result = calculate("(10 + 5) * 3")
        assert "45" in result

    def test_division(self):
        result = calculate("100 / 4")
        assert "25" in result

    def test_power(self):
        result = calculate("2 ** 8")
        assert "256" in result

    def test_empty_input(self):
        result = calculate("calculate")
        assert "provide" in result.lower()

    def test_invalid_expression(self):
        result = calculate("hello world")
        assert "could not evaluate" in result.lower() or "error" in result.lower()
