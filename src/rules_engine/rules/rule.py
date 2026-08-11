"""
Rule Abstraction
================

Defines the :class:`Rule` data class — encapsulating rule metadata, raw expression string,
priority, dependency declarations, and AST compilation caching.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from rules_engine.ast.nodes import ASTNode
from rules_engine.lexer.lexer import Lexer
from rules_engine.parser.parser import Parser


@dataclass
class Rule:
    """A business rule definition.

    Attributes:
        id: Unique identifier for the rule (e.g. ``"premium_customer"``).
        expression: Human-readable expression string.
        description: Description of the business rule.
        priority: Priority value for evaluation order (higher priority evaluated earlier).
        depends_on: List of rule IDs that must match before this rule is evaluated.
    """

    id: str
    expression: str
    description: str = ""
    priority: int = 0
    depends_on: list[str] = field(default_factory=list)
    _ast: ASTNode | None = field(default=None, init=False, repr=False)

    def compile(self) -> ASTNode:
        """Lex, parse, and cache the AST for this rule.

        Returns:
            The root :class:`~rules_engine.ast.nodes.ASTNode`.
        """
        if self._ast is None:
            tokens = Lexer(self.expression).tokenize()
            self._ast = Parser(tokens).parse()
        return self._ast

    @property
    def ast(self) -> ASTNode:
        """Return the compiled AST (compiling on-demand if necessary)."""
        return self.compile()

    def to_dict(self) -> dict[str, Any]:
        """Serialize rule definition to dictionary."""
        return {
            "id": self.id,
            "expression": self.expression,
            "description": self.description,
            "priority": self.priority,
            "depends_on": list(self.depends_on),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Rule:
        """Instantiate a Rule from dictionary data."""
        return cls(
            id=data["id"],
            expression=data["expression"],
            description=data.get("description", ""),
            priority=data.get("priority", 0),
            depends_on=data.get("depends_on", []),
        )
