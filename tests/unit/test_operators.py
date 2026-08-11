"""
Operator Unit Tests
===================

Tests for individual operator implementations and the OperatorRegistry.
"""

from __future__ import annotations

import pytest

from rules_engine.exceptions import EvaluationError
from rules_engine.operators.registry import (
    ContainsOperator,
    EndsWithOperator,
    EqualOperator,
    GreaterEqualOperator,
    GreaterThanOperator,
    LessEqualOperator,
    LessThanOperator,
    NotEqualOperator,
    OperatorRegistry,
    StartsWithOperator,
)


# =====================================================================
# Equality operators
# =====================================================================

class TestEqualOperator:
    op = EqualOperator()

    def test_equal_integers(self):
        assert self.op.evaluate(42, 42) is True

    def test_not_equal_integers(self):
        assert self.op.evaluate(42, 43) is False

    def test_equal_strings(self):
        assert self.op.evaluate("hello", "hello") is True

    def test_not_equal_strings(self):
        assert self.op.evaluate("hello", "world") is False

    def test_equal_booleans(self):
        assert self.op.evaluate(True, True) is True

    def test_equal_none(self):
        assert self.op.evaluate(None, None) is True

    def test_none_not_equal_to_value(self):
        assert self.op.evaluate(None, 0) is False

    def test_int_float_equality(self):
        assert self.op.evaluate(1, 1.0) is True


class TestNotEqualOperator:
    op = NotEqualOperator()

    def test_different_values(self):
        assert self.op.evaluate(1, 2) is True

    def test_same_values(self):
        assert self.op.evaluate(1, 1) is False

    def test_none_not_equal_to_value(self):
        assert self.op.evaluate(None, "hello") is True

    def test_none_equal_to_none(self):
        assert self.op.evaluate(None, None) is False


# =====================================================================
# Ordering operators
# =====================================================================

class TestGreaterThanOperator:
    op = GreaterThanOperator()

    def test_greater(self):
        assert self.op.evaluate(10, 5) is True

    def test_not_greater(self):
        assert self.op.evaluate(5, 10) is False

    def test_equal_is_not_greater(self):
        assert self.op.evaluate(5, 5) is False

    def test_float_comparison(self):
        assert self.op.evaluate(3.14, 2.71) is True

    def test_int_float_cross(self):
        assert self.op.evaluate(10, 9.5) is True

    def test_string_comparison(self):
        assert self.op.evaluate("b", "a") is True

    def test_none_raises(self):
        with pytest.raises(EvaluationError, match="null"):
            self.op.evaluate(None, 5)

    def test_type_mismatch_raises(self):
        with pytest.raises(EvaluationError, match="Cannot compare.*str.*int"):
            self.op.evaluate("hello", 5)


class TestLessThanOperator:
    op = LessThanOperator()

    def test_less(self):
        assert self.op.evaluate(5, 10) is True

    def test_not_less(self):
        assert self.op.evaluate(10, 5) is False

    def test_none_raises(self):
        with pytest.raises(EvaluationError, match="null"):
            self.op.evaluate(5, None)


class TestGreaterEqualOperator:
    op = GreaterEqualOperator()

    def test_greater(self):
        assert self.op.evaluate(10, 5) is True

    def test_equal(self):
        assert self.op.evaluate(5, 5) is True

    def test_less(self):
        assert self.op.evaluate(4, 5) is False


class TestLessEqualOperator:
    op = LessEqualOperator()

    def test_less(self):
        assert self.op.evaluate(5, 10) is True

    def test_equal(self):
        assert self.op.evaluate(5, 5) is True

    def test_greater(self):
        assert self.op.evaluate(6, 5) is False


# =====================================================================
# String operators
# =====================================================================

class TestContainsOperator:
    op = ContainsOperator()

    def test_contains(self):
        assert self.op.evaluate("hello world", "world") is True

    def test_not_contains(self):
        assert self.op.evaluate("hello world", "xyz") is False

    def test_empty_substring(self):
        assert self.op.evaluate("hello", "") is True

    def test_non_string_left_raises(self):
        with pytest.raises(EvaluationError, match="must be a string"):
            self.op.evaluate(42, "hello")

    def test_non_string_right_raises(self):
        with pytest.raises(EvaluationError, match="must be a string"):
            self.op.evaluate("hello", 42)


class TestStartsWithOperator:
    op = StartsWithOperator()

    def test_starts_with(self):
        assert self.op.evaluate("admin@example.com", "admin") is True

    def test_not_starts_with(self):
        assert self.op.evaluate("user@example.com", "admin") is False


class TestEndsWithOperator:
    op = EndsWithOperator()

    def test_ends_with(self):
        assert self.op.evaluate("user@example.com", ".com") is True

    def test_not_ends_with(self):
        assert self.op.evaluate("user@example.org", ".com") is False


# =====================================================================
# Registry
# =====================================================================

class TestOperatorRegistry:

    def test_get_all_comparison_operators(self):
        reg = OperatorRegistry()
        for sym in ("==", "!=", ">", "<", ">=", "<="):
            op = reg.get_comparison(sym)
            assert op is not None

    def test_get_all_string_operators(self):
        reg = OperatorRegistry()
        for name in ("CONTAINS", "STARTS_WITH", "ENDS_WITH"):
            op = reg.get_string_op(name)
            assert op is not None

    def test_unknown_comparison_raises(self):
        reg = OperatorRegistry()
        with pytest.raises(EvaluationError, match="Unknown comparison"):
            reg.get_comparison("~=")

    def test_unknown_string_op_raises(self):
        reg = OperatorRegistry()
        with pytest.raises(EvaluationError, match="Unknown string operator"):
            reg.get_string_op("MATCHES")

    def test_register_custom_comparison(self):
        class AlwaysTrueOp:
            def evaluate(self, left, right):
                return True

        reg = OperatorRegistry()
        reg.register_comparison("~=", AlwaysTrueOp())
        assert reg.get_comparison("~=").evaluate(1, 2) is True

    def test_register_custom_string_op(self):
        class RegexOp:
            def evaluate(self, left, right):
                return True

        reg = OperatorRegistry()
        reg.register_string_op("MATCHES", RegexOp())
        assert reg.get_string_op("MATCHES").evaluate("abc", ".*") is True
