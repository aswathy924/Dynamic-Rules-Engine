"""
Evaluator Unit Tests
====================

End-to-end tests for the full pipeline: expression → lexer → parser → evaluator → result.
Uses the ``eval_expr`` fixture for concise one-liner tests.

Tests cover:
- Simple comparisons
- String comparisons
- Logical AND/OR with short-circuit evaluation
- NOT
- Nested properties (dotted paths)
- Membership (IN)
- String operations (CONTAINS, STARTS_WITH, ENDS_WITH)
- Complex real-world expressions
- Truthiness of bare variables
- Null handling
- Error cases (missing variables, type mismatches)
- Parenthesized grouping
"""

from __future__ import annotations

import pytest

from rules_engine.exceptions import EvaluationError


# =====================================================================
# 1. Simple comparisons
# =====================================================================

class TestSimpleComparisons:

    def test_greater_equal_true(self, eval_expr):
        assert eval_expr("age >= 18", {"age": 25}) is True

    def test_greater_equal_false(self, eval_expr):
        assert eval_expr("age >= 18", {"age": 15}) is False

    def test_greater_equal_exact(self, eval_expr):
        assert eval_expr("age >= 18", {"age": 18}) is True

    def test_less_than_true(self, eval_expr):
        assert eval_expr("age < 18", {"age": 10}) is True

    def test_less_than_false(self, eval_expr):
        assert eval_expr("age < 18", {"age": 25}) is False

    def test_equal_integer(self, eval_expr):
        assert eval_expr("status == 1", {"status": 1}) is True

    def test_not_equal(self, eval_expr):
        assert eval_expr("status != 0", {"status": 1}) is True

    def test_greater_than(self, eval_expr):
        assert eval_expr("score > 90", {"score": 95}) is True

    def test_less_equal(self, eval_expr):
        assert eval_expr("score <= 100", {"score": 100}) is True

    def test_float_comparison(self, eval_expr):
        assert eval_expr("price > 9.99", {"price": 10.50}) is True


# =====================================================================
# 2. String comparisons
# =====================================================================

class TestStringComparisons:

    def test_string_equal(self, eval_expr):
        assert eval_expr('country == "India"', {"country": "India"}) is True

    def test_string_not_equal(self, eval_expr):
        assert eval_expr('country == "India"', {"country": "USA"}) is False

    def test_string_not_equal_operator(self, eval_expr):
        assert eval_expr('country != "India"', {"country": "USA"}) is True


# =====================================================================
# 3. Logical AND / OR
# =====================================================================

class TestLogicalOperators:

    def test_and_both_true(self, eval_expr):
        assert eval_expr(
            'age >= 18 AND country == "India"',
            {"age": 25, "country": "India"},
        ) is True

    def test_and_left_false(self, eval_expr):
        assert eval_expr(
            'age >= 18 AND country == "India"',
            {"age": 15, "country": "India"},
        ) is False

    def test_and_right_false(self, eval_expr):
        assert eval_expr(
            'age >= 18 AND country == "India"',
            {"age": 25, "country": "USA"},
        ) is False

    def test_or_both_false(self, eval_expr):
        assert eval_expr(
            'age >= 18 OR country == "India"',
            {"age": 15, "country": "USA"},
        ) is False

    def test_or_left_true(self, eval_expr):
        assert eval_expr(
            'age >= 18 OR country == "India"',
            {"age": 25, "country": "USA"},
        ) is True

    def test_or_right_true(self, eval_expr):
        assert eval_expr(
            'age >= 18 OR country == "India"',
            {"age": 15, "country": "India"},
        ) is True

    def test_three_conditions_with_and(self, eval_expr):
        assert eval_expr(
            'age >= 18 AND country == "India" AND account_type == "premium"',
            {"age": 25, "country": "India", "account_type": "premium"},
        ) is True

    def test_three_conditions_with_and_one_false(self, eval_expr):
        assert eval_expr(
            'age >= 18 AND country == "India" AND account_type == "premium"',
            {"age": 25, "country": "India", "account_type": "basic"},
        ) is False


# =====================================================================
# 4. Short-circuit evaluation
# =====================================================================

class TestShortCircuit:

    def test_and_short_circuits_on_false(self, eval_expr):
        """If left side of AND is False, right side should NOT be evaluated.
        This means a missing variable on the right should not raise."""
        assert eval_expr("age >= 18 AND missing_var == true", {"age": 10}) is False

    def test_or_short_circuits_on_true(self, eval_expr):
        """If left side of OR is True, right side should NOT be evaluated."""
        assert eval_expr("age >= 18 OR missing_var == true", {"age": 25}) is True


# =====================================================================
# 5. NOT
# =====================================================================

class TestNot:

    def test_not_true(self, eval_expr):
        assert eval_expr("NOT verified", {"verified": True}) is False

    def test_not_false(self, eval_expr):
        assert eval_expr("NOT verified", {"verified": False}) is True

    def test_not_with_comparison(self, eval_expr):
        assert eval_expr("NOT age >= 18", {"age": 15}) is True

    def test_double_not(self, eval_expr):
        assert eval_expr("NOT NOT verified", {"verified": True}) is True


# =====================================================================
# 6. Nested properties
# =====================================================================

class TestNestedProperties:

    def test_one_level(self, eval_expr):
        assert eval_expr("user.age >= 18", {"user": {"age": 25}}) is True

    def test_two_levels(self, eval_expr):
        data = {"user": {"address": {"country": "India"}}}
        assert eval_expr('user.address.country == "India"', data) is True

    def test_nested_false(self, eval_expr):
        data = {"user": {"address": {"country": "USA"}}}
        assert eval_expr('user.address.country == "India"', data) is False

    def test_missing_nested_key_raises(self, eval_expr):
        with pytest.raises(EvaluationError, match="Undefined variable"):
            eval_expr("user.email == \"a@b.com\"", {"user": {"name": "Alice"}})


# =====================================================================
# 7. Membership (IN)
# =====================================================================

class TestMembership:

    def test_in_match(self, eval_expr):
        assert eval_expr(
            'country IN ["India", "USA", "UK"]',
            {"country": "India"},
        ) is True

    def test_in_no_match(self, eval_expr):
        assert eval_expr(
            'country IN ["India", "USA", "UK"]',
            {"country": "France"},
        ) is False

    def test_in_with_numbers(self, eval_expr):
        assert eval_expr("status IN [1, 2, 3]", {"status": 2}) is True

    def test_in_empty_list(self, eval_expr):
        assert eval_expr("x IN []", {"x": 1}) is False


# =====================================================================
# 8. String operations
# =====================================================================

class TestStringOperations:

    def test_contains_match(self, eval_expr):
        assert eval_expr('name CONTAINS "John"', {"name": "John Doe"}) is True

    def test_contains_no_match(self, eval_expr):
        assert eval_expr('name CONTAINS "John"', {"name": "Jane Doe"}) is False

    def test_starts_with_match(self, eval_expr):
        assert eval_expr(
            'email STARTS_WITH "admin"',
            {"email": "admin@example.com"},
        ) is True

    def test_starts_with_no_match(self, eval_expr):
        assert eval_expr(
            'email STARTS_WITH "admin"',
            {"email": "user@example.com"},
        ) is False

    def test_ends_with_match(self, eval_expr):
        assert eval_expr(
            'email ENDS_WITH ".com"',
            {"email": "user@example.com"},
        ) is True

    def test_ends_with_no_match(self, eval_expr):
        assert eval_expr(
            'email ENDS_WITH ".com"',
            {"email": "user@example.org"},
        ) is False

    def test_string_op_on_non_string_raises(self, eval_expr):
        with pytest.raises(EvaluationError, match="must be a string"):
            eval_expr('age CONTAINS "18"', {"age": 18})


# =====================================================================
# 9. Complex real-world expressions
# =====================================================================

class TestComplexExpressions:

    def test_premium_customer_rule(self, eval_expr):
        """The example from the project description."""
        assert eval_expr(
            'age >= 18 AND country == "India" AND account_type == "premium"',
            {"age": 25, "country": "India", "account_type": "premium"},
        ) is True

    def test_parenthesized_or_and(self, eval_expr):
        assert eval_expr(
            '(age >= 18 AND country == "India") OR verified == true',
            {"age": 15, "country": "USA", "verified": True},
        ) is True

    def test_parenthesized_or_and_false(self, eval_expr):
        assert eval_expr(
            '(age >= 18 AND country == "India") OR verified == true',
            {"age": 15, "country": "USA", "verified": False},
        ) is False

    def test_not_with_parenthesized_or(self, eval_expr):
        assert eval_expr(
            "NOT (a OR b)",
            {"a": False, "b": False},
        ) is True

    def test_mixed_membership_and_comparison(self, eval_expr):
        assert eval_expr(
            'country IN ["India", "USA"] AND age >= 18',
            {"country": "India", "age": 25},
        ) is True

    def test_string_op_combined_with_logic(self, eval_expr):
        assert eval_expr(
            'name CONTAINS "admin" AND NOT banned',
            {"name": "admin_user", "banned": False},
        ) is True

    def test_full_featured_expression(self, eval_expr):
        expr = (
            '(age >= 18 AND country IN ["India", "USA"]) '
            'OR (name CONTAINS "admin" AND NOT banned)'
        )
        # First branch matches
        assert eval_expr(expr, {
            "age": 25,
            "country": "India",
            "name": "user",
            "banned": False,
        }) is True
        # Second branch matches
        assert eval_expr(expr, {
            "age": 15,
            "country": "UK",
            "name": "admin_root",
            "banned": False,
        }) is True
        # Neither branch matches
        assert eval_expr(expr, {
            "age": 15,
            "country": "UK",
            "name": "user",
            "banned": True,
        }) is False


# =====================================================================
# 10. Truthiness of bare variables
# =====================================================================

class TestTruthiness:

    def test_true_variable(self, eval_expr):
        assert eval_expr("verified", {"verified": True}) is True

    def test_false_variable(self, eval_expr):
        assert eval_expr("verified", {"verified": False}) is False

    def test_none_is_falsy(self, eval_expr):
        assert eval_expr("value", {"value": None}) is False

    def test_zero_is_falsy(self, eval_expr):
        assert eval_expr("count", {"count": 0}) is False

    def test_empty_string_is_falsy(self, eval_expr):
        assert eval_expr("name", {"name": ""}) is False

    def test_non_empty_string_is_truthy(self, eval_expr):
        assert eval_expr("name", {"name": "Alice"}) is True

    def test_positive_int_is_truthy(self, eval_expr):
        assert eval_expr("count", {"count": 5}) is True


# =====================================================================
# 11. Null handling
# =====================================================================

class TestNullHandling:

    def test_equal_to_null(self, eval_expr):
        assert eval_expr("value == null", {"value": None}) is True

    def test_not_equal_to_null(self, eval_expr):
        assert eval_expr("value != null", {"value": "hello"}) is True

    def test_equal_to_null_when_not_null(self, eval_expr):
        assert eval_expr("value == null", {"value": 42}) is False

    def test_ordering_with_null_raises(self, eval_expr):
        with pytest.raises(EvaluationError, match="null"):
            eval_expr("value > null", {"value": 5})


# =====================================================================
# 12. Error cases
# =====================================================================

class TestErrors:

    def test_missing_variable_raises(self, eval_expr):
        with pytest.raises(EvaluationError, match="Undefined variable"):
            eval_expr("missing >= 18", {})

    def test_type_mismatch_in_ordering(self, eval_expr):
        with pytest.raises(EvaluationError, match="Cannot compare"):
            eval_expr('age > "hello"', {"age": 25})

    def test_string_op_on_int_raises(self, eval_expr):
        with pytest.raises(EvaluationError, match="must be a string"):
            eval_expr('value CONTAINS "x"', {"value": 123})


# =====================================================================
# 13. Convenience function
# =====================================================================

class TestConvenienceFunction:

    def test_import_and_use(self):
        from rules_engine import evaluate
        assert evaluate('age >= 18', {"age": 25}) is True

    def test_returns_bool(self):
        from rules_engine import evaluate
        result = evaluate('age >= 18', {"age": 25})
        assert isinstance(result, bool)
