from __future__ import annotations

from typing import Iterator

from rules_engine.exceptions import ValidationError
from rules_engine.rules.rule import Rule


class RuleSet:
    """Container for managing a set of rules.

    Guarantees unique rule IDs and provides sorting by priority and dependency validation.

    Usage::

        ruleset = RuleSet()
        ruleset.add_rule(Rule(id="r1", expression="age >= 18", priority=10))
        ruleset.add_rule(Rule(id="r2", expression="vip == true", priority=20))
    """

    def __init__(self, rules: list[Rule] | None = None) -> None:
        self._rules: dict[str, Rule] = {}
        if rules:
            for rule in rules:
                self.add_rule(rule)

    def add_rule(self, rule: Rule) -> None:
        """Add a rule to the set.

        Raises:
            ValidationError: If a rule with the same ID already exists.
        """
        if rule.id in self._rules:
            raise ValidationError(f"Duplicate rule ID: '{rule.id}'")
        self._rules[rule.id] = rule

    def remove_rule(self, rule_id: str) -> None:
        """Remove a rule by ID.

        Raises:
            ValidationError: If the rule ID does not exist.
        """
        if rule_id not in self._rules:
            raise ValidationError(f"Rule with ID '{rule_id}' not found")
        del self._rules[rule_id]

    def get_rule(self, rule_id: str) -> Rule:
        """Retrieve a rule by ID.

        Raises:
            ValidationError: If the rule ID does not exist.
        """
        if rule_id not in self._rules:
            raise ValidationError(f"Rule with ID '{rule_id}' not found")
        return self._rules[rule_id]

    def has_rule(self, rule_id: str) -> bool:
        """Check if a rule exists in the set."""
        return rule_id in self._rules

    def get_sorted_rules(self) -> list[Rule]:
        """Return rules sorted by priority descending (highest priority first)."""
        return sorted(self._rules.values(), key=lambda r: r.priority, reverse=True)

    def validate_dependencies(self) -> None:
        """Validate that all rule dependencies exist and contain no circular dependencies.

        Raises:
            ValidationError: On missing dependency or circular reference.
        """
        # 1. Check all target dependencies exist
        for rule in self._rules.values():
            for dep_id in rule.depends_on:
                if dep_id not in self._rules:
                    raise ValidationError(
                        f"Rule '{rule.id}' depends on unknown rule '{dep_id}'"
                    )

        # 2. Check for circular dependencies using DFS cycle detection
        visited: dict[str, int] = {rid: 0 for rid in self._rules}  # 0=unvisited, 1=visiting, 2=visited

        def visit(rule_id: str, path: list[str]) -> None:
            visited[rule_id] = 1
            path.append(rule_id)
            for dep_id in self._rules[rule_id].depends_on:
                if visited[dep_id] == 1:
                    cycle = " -> ".join(path[path.index(dep_id):] + [dep_id])
                    raise ValidationError(f"Circular rule dependency detected: {cycle}")
                if visited[dep_id] == 0:
                    visit(dep_id, path)
            path.pop()
            visited[rule_id] = 2

        for rid in self._rules:
            if visited[rid] == 0:
                visit(rid, [])

    def __len__(self) -> int:
        return len(self._rules)

    def __iter__(self) -> Iterator[Rule]:
        return iter(self.get_sorted_rules())

    def __repr__(self) -> str:
        return f"RuleSet(count={len(self._rules)})"
