

from __future__ import annotations

from typing import Any, Protocol

from rules_engine.exceptions import EvaluationError


# =====================================================================
# Protocols
# =====================================================================


class ComparisonOperator(Protocol):
    """Protocol for comparison operators (==, !=, >, <, >=, <=)."""

    def evaluate(self, left: Any, right: Any) -> bool: ...


class StringOperator(Protocol):
    """Protocol for string operators (CONTAINS, STARTS_WITH, ENDS_WITH)."""

    def evaluate(self, left: str, right: str) -> bool: ...


# =====================================================================
# Comparison operator implementations
# =====================================================================


class EqualOperator:
    """Implements ``==``. Supports all types including None."""

    def evaluate(self, left: Any, right: Any) -> bool:
        return left == right


class NotEqualOperator:
    """Implements ``!=``. Supports all types including None."""

    def evaluate(self, left: Any, right: Any) -> bool:
        return left != right


def _check_ordering_types(left: Any, right: Any, operator: str) -> None:
    """Validate that both operands support ordering (not None, compatible types)."""
    if left is None or right is None:
        raise EvaluationError(
            f"Cannot use '{operator}' with null values: "
            f"{left!r} {operator} {right!r}"
        )
    # Allow int/float cross-comparisons (Python handles this natively).
    left_numeric = isinstance(left, (int, float))
    right_numeric = isinstance(right, (int, float))
    if left_numeric and right_numeric:
        return
    # Otherwise, types must match.
    if type(left) is not type(right):
        raise EvaluationError(
            f"Cannot compare {type(left).__name__} with {type(right).__name__} "
            f"using '{operator}': {left!r} {operator} {right!r}"
        )


class GreaterThanOperator:
    """Implements ``>``. Rejects None and incompatible types."""

    def evaluate(self, left: Any, right: Any) -> bool:
        _check_ordering_types(left, right, ">")
        return left > right


class LessThanOperator:
    """Implements ``<``. Rejects None and incompatible types."""

    def evaluate(self, left: Any, right: Any) -> bool:
        _check_ordering_types(left, right, "<")
        return left < right


class GreaterEqualOperator:
    """Implements ``>=``. Rejects None and incompatible types."""

    def evaluate(self, left: Any, right: Any) -> bool:
        _check_ordering_types(left, right, ">=")
        return left >= right


class LessEqualOperator:
    """Implements ``<=``. Rejects None and incompatible types."""

    def evaluate(self, left: Any, right: Any) -> bool:
        _check_ordering_types(left, right, "<=")
        return left <= right


# =====================================================================
# String operator implementations
# =====================================================================


def _check_string_types(left: Any, right: Any, operator: str) -> None:
    """Validate that both operands are strings."""
    if not isinstance(left, str):
        raise EvaluationError(
            f"Left operand of '{operator}' must be a string, "
            f"got {type(left).__name__}: {left!r}"
        )
    if not isinstance(right, str):
        raise EvaluationError(
            f"Right operand of '{operator}' must be a string, "
            f"got {type(right).__name__}: {right!r}"
        )


class ContainsOperator:
    """Implements ``CONTAINS``: checks if left string contains right."""

    def evaluate(self, left: str, right: str) -> bool:
        _check_string_types(left, right, "CONTAINS")
        return right in left


class StartsWithOperator:
    """Implements ``STARTS_WITH``: checks if left starts with right."""

    def evaluate(self, left: str, right: str) -> bool:
        _check_string_types(left, right, "STARTS_WITH")
        return left.startswith(right)


class EndsWithOperator:
    """Implements ``ENDS_WITH``: checks if left ends with right."""

    def evaluate(self, left: str, right: str) -> bool:
        _check_string_types(left, right, "ENDS_WITH")
        return left.endswith(right)


# =====================================================================
# Registry
# =====================================================================


class OperatorRegistry:
    """Maps operator strings to their implementations.

    Comes pre-loaded with all built-in operators. Custom operators can
    be registered via :meth:`register_comparison` and
    :meth:`register_string_op`.

    Usage::

        registry = OperatorRegistry()
        result = registry.get_comparison(">=").evaluate(25, 18)  # True
    """

    def __init__(self) -> None:
        self._comparison_ops: dict[str, ComparisonOperator] = {}
        self._string_ops: dict[str, StringOperator] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register all built-in operators."""
        self._comparison_ops["=="] = EqualOperator()
        self._comparison_ops["!="] = NotEqualOperator()
        self._comparison_ops[">"] = GreaterThanOperator()
        self._comparison_ops["<"] = LessThanOperator()
        self._comparison_ops[">="] = GreaterEqualOperator()
        self._comparison_ops["<="] = LessEqualOperator()

        self._string_ops["CONTAINS"] = ContainsOperator()
        self._string_ops["STARTS_WITH"] = StartsWithOperator()
        self._string_ops["ENDS_WITH"] = EndsWithOperator()

    def register_comparison(self, symbol: str, operator: ComparisonOperator) -> None:
        """Register a custom comparison operator.

        Args:
            symbol: The operator symbol (e.g., ``"~="``).
            operator: An object with an ``evaluate(left, right) -> bool`` method.
        """
        self._comparison_ops[symbol] = operator

    def register_string_op(self, name: str, operator: StringOperator) -> None:
        """Register a custom string operator.

        Args:
            name: The operator name (e.g., ``"MATCHES"``).
            operator: An object with an ``evaluate(left, right) -> bool`` method.
        """
        self._string_ops[name] = operator

    def get_comparison(self, symbol: str) -> ComparisonOperator:
        """Look up a comparison operator by symbol.

        Raises:
            EvaluationError: If the operator is not registered.
        """
        op = self._comparison_ops.get(symbol)
        if op is None:
            raise EvaluationError(f"Unknown comparison operator: '{symbol}'")
        return op

    def get_string_op(self, name: str) -> StringOperator:
        """Look up a string operator by name.

        Raises:
            EvaluationError: If the operator is not registered.
        """
        op = self._string_ops.get(name)
        if op is None:
            raise EvaluationError(f"Unknown string operator: '{name}'")
        return op
