
from __future__ import annotations

from typing import Any

from rules_engine.exceptions import EvaluationError


class EvaluationContext:
    """Read-only wrapper around a data dictionary for variable resolution.

    Usage::

        ctx = EvaluationContext({"user": {"age": 25, "name": "Alice"}})
        ctx.resolve("user.age")   # → 25
        ctx.resolve("user.name")  # → "Alice"

    Args:
        data: The data dictionary to evaluate expressions against.

    Raises:
        EvaluationError: When a variable cannot be resolved.
    """

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    @property
    def data(self) -> dict[str, Any]:
        """Return the underlying data dictionary (read-only access)."""
        return self._data

    def resolve(self, name: str) -> Any:
        """Resolve a variable name to its value in the data.

        Supports dotted paths for nested access. For example,
        ``"user.address.country"`` traverses
        ``data["user"]["address"]["country"]``.

        Args:
            name: The variable name, possibly containing dots.

        Returns:
            The resolved value.

        Raises:
            EvaluationError: If any key in the path is missing, or if an
                intermediate value is not a dictionary.
        """
        parts = name.split(".")
        current: Any = self._data

        for i, part in enumerate(parts):
            if not isinstance(current, dict):
                traversed = ".".join(parts[:i])
                raise EvaluationError(
                    f"Cannot access '{part}' on non-dict value at '{traversed}'. "
                    f"Expected a dict, got {type(current).__name__}"
                )

            if part not in current:
                full_path = ".".join(parts[: i + 1])
                raise EvaluationError(
                    f"Undefined variable: '{full_path}'. "
                    f"Available keys at this level: {sorted(current.keys())}"
                )

            current = current[part]

        return current

    def has(self, name: str) -> bool:
        """Check whether a variable can be resolved without raising.

        Args:
            name: The variable name, possibly containing dots.

        Returns:
            ``True`` if the variable exists, ``False`` otherwise.
        """
        try:
            self.resolve(name)
            return True
        except EvaluationError:
            return False

    def __repr__(self) -> str:
        keys = sorted(self._data.keys())
        return f"EvaluationContext(keys={keys})"
