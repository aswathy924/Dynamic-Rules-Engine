"""
AST Node Unit Tests
===================

Tests for AST node construction, immutability, repr, and visitor dispatch.
"""

from __future__ import annotations

from typing import Any
from dataclasses import FrozenInstanceError

import pytest

from rules_engine.ast import (
    ASTNode,
    ASTVisitor,
    ComparisonNode,
    GroupNode,
    LiteralNode,
    LogicalNode,
    MembershipNode,
    NotNode,
    StringOpNode,
    VariableNode,
)


# =====================================================================
# A concrete visitor for testing dispatch
# =====================================================================

class NodeNameVisitor(ASTVisitor):
    """A simple visitor that returns the class name of each node."""

    def visit_literal(self, node: LiteralNode) -> str:
        return "literal"

    def visit_variable(self, node: VariableNode) -> str:
        return "variable"

    def visit_comparison(self, node: ComparisonNode) -> str:
        return "comparison"

    def visit_logical(self, node: LogicalNode) -> str:
        return "logical"

    def visit_not(self, node: NotNode) -> str:
        return "not"

    def visit_membership(self, node: MembershipNode) -> str:
        return "membership"

    def visit_string_op(self, node: StringOpNode) -> str:
        return "string_op"

    def visit_group(self, node: GroupNode) -> str:
        return "group"


# =====================================================================
# 1. Node construction
# =====================================================================

class TestNodeConstruction:

    def test_literal_node_integer(self):
        node = LiteralNode(value=42)
        assert node.value == 42

    def test_literal_node_string(self):
        node = LiteralNode(value="hello")
        assert node.value == "hello"

    def test_literal_node_boolean(self):
        node = LiteralNode(value=True)
        assert node.value is True

    def test_literal_node_none(self):
        node = LiteralNode(value=None)
        assert node.value is None

    def test_variable_node(self):
        node = VariableNode(name="age")
        assert node.name == "age"

    def test_variable_node_dotted(self):
        node = VariableNode(name="user.address.country")
        assert node.name == "user.address.country"

    def test_comparison_node(self):
        node = ComparisonNode(
            left=VariableNode(name="age"),
            operator=">=",
            right=LiteralNode(value=18),
        )
        assert node.operator == ">="
        assert isinstance(node.left, VariableNode)
        assert isinstance(node.right, LiteralNode)

    def test_logical_node_and(self):
        node = LogicalNode(
            operator="AND",
            left=LiteralNode(value=True),
            right=LiteralNode(value=False),
        )
        assert node.operator == "AND"

    def test_logical_node_or(self):
        node = LogicalNode(
            operator="OR",
            left=LiteralNode(value=True),
            right=LiteralNode(value=False),
        )
        assert node.operator == "OR"

    def test_not_node(self):
        node = NotNode(operand=VariableNode(name="verified"))
        assert isinstance(node.operand, VariableNode)

    def test_membership_node(self):
        node = MembershipNode(
            target=VariableNode(name="country"),
            values=(LiteralNode("India"), LiteralNode("USA")),
        )
        assert len(node.values) == 2

    def test_string_op_node(self):
        node = StringOpNode(
            left=VariableNode(name="name"),
            operator="CONTAINS",
            right=LiteralNode(value="John"),
        )
        assert node.operator == "CONTAINS"

    def test_group_node(self):
        inner = ComparisonNode(
            left=VariableNode("age"),
            operator=">=",
            right=LiteralNode(18),
        )
        node = GroupNode(expression=inner)
        assert isinstance(node.expression, ComparisonNode)


# =====================================================================
# 2. Immutability (frozen)
# =====================================================================

class TestImmutability:

    def test_literal_node_is_frozen(self):
        node = LiteralNode(value=42)
        with pytest.raises(FrozenInstanceError):
            node.value = 99  # type: ignore[misc]

    def test_variable_node_is_frozen(self):
        node = VariableNode(name="age")
        with pytest.raises(FrozenInstanceError):
            node.name = "height"  # type: ignore[misc]

    def test_comparison_node_is_frozen(self):
        node = ComparisonNode(
            left=VariableNode("age"),
            operator=">=",
            right=LiteralNode(18),
        )
        with pytest.raises(FrozenInstanceError):
            node.operator = "=="  # type: ignore[misc]


# =====================================================================
# 3. Repr
# =====================================================================

class TestRepr:

    def test_literal_repr(self):
        assert repr(LiteralNode(42)) == "LiteralNode(42)"

    def test_literal_string_repr(self):
        assert repr(LiteralNode("hello")) == "LiteralNode('hello')"

    def test_variable_repr(self):
        assert repr(VariableNode("age")) == "VariableNode('age')"

    def test_not_repr(self):
        r = repr(NotNode(operand=VariableNode("verified")))
        assert "NotNode" in r
        assert "VariableNode" in r

    def test_membership_repr(self):
        node = MembershipNode(
            target=VariableNode("x"),
            values=(LiteralNode(1), LiteralNode(2)),
        )
        r = repr(node)
        assert "MembershipNode" in r
        assert "IN" in r

    def test_group_repr(self):
        node = GroupNode(expression=LiteralNode(True))
        assert "GroupNode" in repr(node)


# =====================================================================
# 4. Visitor dispatch
# =====================================================================

class TestVisitorDispatch:

    visitor = NodeNameVisitor()

    def test_literal_dispatch(self):
        assert LiteralNode(42).accept(self.visitor) == "literal"

    def test_variable_dispatch(self):
        assert VariableNode("age").accept(self.visitor) == "variable"

    def test_comparison_dispatch(self):
        node = ComparisonNode(VariableNode("a"), "==", LiteralNode(1))
        assert node.accept(self.visitor) == "comparison"

    def test_logical_dispatch(self):
        node = LogicalNode("AND", LiteralNode(True), LiteralNode(False))
        assert node.accept(self.visitor) == "logical"

    def test_not_dispatch(self):
        node = NotNode(VariableNode("x"))
        assert node.accept(self.visitor) == "not"

    def test_membership_dispatch(self):
        node = MembershipNode(VariableNode("x"), (LiteralNode(1),))
        assert node.accept(self.visitor) == "membership"

    def test_string_op_dispatch(self):
        node = StringOpNode(VariableNode("n"), "CONTAINS", LiteralNode("a"))
        assert node.accept(self.visitor) == "string_op"

    def test_group_dispatch(self):
        node = GroupNode(LiteralNode(1))
        assert node.accept(self.visitor) == "group"


# =====================================================================
# 5. ASTNode is abstract
# =====================================================================

class TestASTNodeAbstract:

    def test_cannot_instantiate_base_class(self):
        with pytest.raises(TypeError):
            ASTNode()  # type: ignore[abstract]
