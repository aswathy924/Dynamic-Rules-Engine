"""
Evaluation Results
==================

Data structures representing evaluation outcomes for individual rules
and rule sets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class RuleResult:
    """Evaluation result for a single rule.

    Attributes:
        rule_id: The ID of the rule evaluated.
        matched: Whether the rule evaluated to True.
        error: Error message string if evaluation failed, else None.
        execution_time_ms: Execution duration in milliseconds.
        details: Additional contextual details or breakdown.
    """

    rule_id: str
    matched: bool
    error: str | None = None
    execution_time_ms: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert result to a dictionary representation."""
        res: dict[str, Any] = {
            "rule_id": self.rule_id,
            "matched": self.matched,
            "execution_time_ms": round(self.execution_time_ms, 3),
            "details": self.details,
        }
        if self.error is not None:
            res["error"] = self.error
        return res


@dataclass(frozen=True, slots=True)
class RuleSetResult:
    """Evaluation summary for a batch of rules.

    Attributes:
        matched_rules: List of RuleResults that evaluated to matched=True.
        all_results: List of all RuleResults in evaluation order.
        total_rules: Total number of rules evaluated.
        matched_count: Number of rules matched.
        execution_time_ms: Total batch execution duration in milliseconds.
    """

    matched_rules: list[RuleResult]
    all_results: list[RuleResult]
    total_rules: int
    matched_count: int
    execution_time_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Convert set result to a dictionary representation."""
        return {
            "total_rules": self.total_rules,
            "matched_count": self.matched_count,
            "execution_time_ms": round(self.execution_time_ms, 3),
            "matched_rules": [r.to_dict() for r in self.matched_rules],
            "all_results": [r.to_dict() for r in self.all_results],
        }
