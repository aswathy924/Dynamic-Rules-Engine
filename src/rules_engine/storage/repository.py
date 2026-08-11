"""
Rule Repository Interface
=========================

Defines the abstract interface for persisting and retrieving rules,
decoupling the core rules engine from specific database technologies.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from rules_engine.rules.rule import Rule
from rules_engine.rules.ruleset import RuleSet


class RuleRepository(ABC):
    """Abstract interface for rule persistence."""

    @abstractmethod
    def save(self, rule: Rule) -> Rule:
        """Create or update a rule.

        Args:
            rule: The :class:`~rules_engine.rules.rule.Rule` to save.

        Returns:
            The saved :class:`~rules_engine.rules.rule.Rule` instance.
        """
        ...

    @abstractmethod
    def get(self, rule_id: str) -> Rule | None:
        """Retrieve a rule by ID.

        Args:
            rule_id: Unique rule identifier.

        Returns:
            The :class:`~rules_engine.rules.rule.Rule` if found, else None.
        """
        ...

    @abstractmethod
    def list_all(self) -> list[Rule]:
        """Fetch all stored rules sorted by priority descending."""
        ...

    @abstractmethod
    def delete(self, rule_id: str) -> bool:
        """Delete a rule by ID.

        Args:
            rule_id: Unique rule identifier.

        Returns:
            True if the rule was found and deleted, False otherwise.
        """
        ...

    def to_ruleset(self) -> RuleSet:
        """Load all stored rules into a :class:`~rules_engine.rules.ruleset.RuleSet`."""
        rules = self.list_all()
        return RuleSet(rules)
