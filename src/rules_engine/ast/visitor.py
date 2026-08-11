from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from rules_engine.ast.nodes import (
        ComparisonNode,
        GroupNode,
        LiteralNode,
        LogicalNode,
        MembershipNode,
        NotNode,
        StringOpNode,
        VariableNode,
    )


class ASTVisitor(ABC):
    """Abstract visitor for AST nodes.

    Implement one ``visit_*`` method per node type. Each method receives
    the node and should return a value appropriate for the visitor's purpose
    (e.g., a boolean for evaluation, a string for explanation).
    """

    @abstractmethod
    def visit_literal(self, node: LiteralNode) -> Any: ...

    @abstractmethod
    def visit_variable(self, node: VariableNode) -> Any: ...

    @abstractmethod
    def visit_comparison(self, node: ComparisonNode) -> Any: ...

    @abstractmethod
    def visit_logical(self, node: LogicalNode) -> Any: ...

    @abstractmethod
    def visit_not(self, node: NotNode) -> Any: ...

    @abstractmethod
    def visit_membership(self, node: MembershipNode) -> Any: ...

    @abstractmethod
    def visit_string_op(self, node: StringOpNode) -> Any: ...

    @abstractmethod
    def visit_group(self, node: GroupNode) -> Any: ...
