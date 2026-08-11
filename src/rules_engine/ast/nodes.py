from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from rules_engine.ast.visitor import ASTVisitor


# =====================================================================
# Abstract base
# =====================================================================


class ASTNode(ABC):
    """Abstract base class for all AST nodes.

    Every concrete node must implement :meth:`accept` to support the
    Visitor pattern.
    """

    @abstractmethod
    def accept(self, visitor: ASTVisitor) -> Any:
        """Dispatch to the appropriate ``visit_*`` method on *visitor*."""
        ...


# =====================================================================
# Leaf nodes
# =====================================================================


@dataclass(frozen=True, slots=True)
class LiteralNode(ASTNode):
    """A literal value: integer, float, string, boolean, or null.

    Examples::

        42        → LiteralNode(value=42)
        "hello"   → LiteralNode(value="hello")
        true      → LiteralNode(value=True)
        null      → LiteralNode(value=None)
    """

    value: Any

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_literal(self)

    def __repr__(self) -> str:
        return f"LiteralNode({self.value!r})"


@dataclass(frozen=True, slots=True)
class VariableNode(ASTNode):
    """A variable reference, possibly dotted for nested property access.

    Examples::

        age                  → VariableNode(name="age")
        user.address.country → VariableNode(name="user.address.country")
    """

    name: str

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_variable(self)

    def __repr__(self) -> str:
        return f"VariableNode({self.name!r})"


# =====================================================================
# Expression nodes
# =====================================================================


@dataclass(frozen=True, slots=True)
class ComparisonNode(ASTNode):
    """A comparison between two expressions.

    Operators: ``==``, ``!=``, ``>``, ``<``, ``>=``, ``<=``

    Example::

        age >= 18  →  ComparisonNode(
            left=VariableNode("age"),
            operator=">=",
            right=LiteralNode(18),
        )
    """

    left: ASTNode
    operator: str
    right: ASTNode

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_comparison(self)

    def __repr__(self) -> str:
        return f"ComparisonNode({self.left!r} {self.operator} {self.right!r})"


@dataclass(frozen=True, slots=True)
class LogicalNode(ASTNode):
    """A logical AND / OR combining two sub-expressions.

    Example::

        age >= 18 AND verified  →  LogicalNode(
            operator="AND",
            left=ComparisonNode(...),
            right=VariableNode("verified"),
        )
    """

    operator: str  # "AND" or "OR"
    left: ASTNode
    right: ASTNode

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_logical(self)

    def __repr__(self) -> str:
        return f"LogicalNode({self.left!r} {self.operator} {self.right!r})"


@dataclass(frozen=True, slots=True)
class NotNode(ASTNode):
    """Logical negation of a sub-expression.

    Example::

        NOT verified  →  NotNode(operand=VariableNode("verified"))
    """

    operand: ASTNode

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_not(self)

    def __repr__(self) -> str:
        return f"NotNode({self.operand!r})"


@dataclass(frozen=True, slots=True)
class MembershipNode(ASTNode):
    """Membership test: checks whether a value is in a list.

    Example::

        country IN ["India", "USA"]  →  MembershipNode(
            target=VariableNode("country"),
            values=(LiteralNode("India"), LiteralNode("USA")),
        )
    """

    target: ASTNode
    values: tuple[ASTNode, ...]

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_membership(self)

    def __repr__(self) -> str:
        vals = ", ".join(repr(v) for v in self.values)
        return f"MembershipNode({self.target!r} IN [{vals}])"


@dataclass(frozen=True, slots=True)
class StringOpNode(ASTNode):
    """A string operation: CONTAINS, STARTS_WITH, or ENDS_WITH.

    Example::

        name CONTAINS "John"  →  StringOpNode(
            left=VariableNode("name"),
            operator="CONTAINS",
            right=LiteralNode("John"),
        )
    """

    left: ASTNode
    operator: str  # "CONTAINS", "STARTS_WITH", or "ENDS_WITH"
    right: ASTNode

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_string_op(self)

    def __repr__(self) -> str:
        return f"StringOpNode({self.left!r} {self.operator} {self.right!r})"


@dataclass(frozen=True, slots=True)
class GroupNode(ASTNode):
    """A parenthesized sub-expression.

    Semantically equivalent to its inner ``expression``, but preserved in
    the AST so the explainer can show grouping faithfully.

    Example::

        (age >= 18)  →  GroupNode(expression=ComparisonNode(...))
    """

    expression: ASTNode

    def accept(self, visitor: ASTVisitor) -> Any:
        return visitor.visit_group(self)

    def __repr__(self) -> str:
        return f"GroupNode({self.expression!r})"
