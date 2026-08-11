from __future__ import annotations

from typing import Any

from rules_engine.ast.nodes import (
    ASTNode,
    ComparisonNode,
    GroupNode,
    LiteralNode,
    LogicalNode,
    MembershipNode,
    NotNode,
    StringOpNode,
    VariableNode,
)
from rules_engine.ast.visitor import ASTVisitor
from rules_engine.context import EvaluationContext
from rules_engine.exceptions import EvaluationError
from rules_engine.operators import OperatorRegistry


class Evaluator(ASTVisitor):
    """AST evaluator that produces boolean results from expression trees.

    Usage::

        from rules_engine.context import EvaluationContext
        from rules_engine.operators import OperatorRegistry

        ctx = EvaluationContext({"age": 25, "country": "India"})
        registry = OperatorRegistry()
        evaluator = Evaluator(ctx, registry)
        result = evaluator.evaluate(ast_node)  # True / False

    Args:
        context: The data context to resolve variables against.
        operators: The operator registry for comparison/string operations.
    """

    def __init__(
        self,
        context: EvaluationContext,
        operators: OperatorRegistry | None = None,
    ) -> None:
        self._context = context
        self._operators = operators or OperatorRegistry()

    def evaluate(self, node: ASTNode) -> bool:
        """Evaluate an AST node and return a boolean result.

        Args:
            node: The root AST node to evaluate.

        Returns:
            The boolean result of the evaluation.

        Raises:
            EvaluationError: On runtime errors (missing variables,
                type mismatches, etc.).
        """
        result = node.accept(self)
        return bool(result)

    # ------------------------------------------------------------------
    # Visitor methods
    # ------------------------------------------------------------------

    def visit_literal(self, node: LiteralNode) -> Any:
        """Return the literal value as-is."""
        return node.value

    def visit_variable(self, node: VariableNode) -> Any:
        """Resolve the variable from the evaluation context."""
        return self._context.resolve(node.name)

    def visit_comparison(self, node: ComparisonNode) -> bool:
        """Evaluate a comparison expression (==, !=, >, <, >=, <=)."""
        left = node.left.accept(self)
        right = node.right.accept(self)
        op = self._operators.get_comparison(node.operator)
        return op.evaluate(left, right)

    def visit_logical(self, node: LogicalNode) -> bool:
        """Evaluate a logical AND/OR with short-circuit semantics."""
        left_result = bool(node.left.accept(self))

        if node.operator == "AND":
            # Short-circuit: if left is False, don't evaluate right.
            if not left_result:
                return False
            return bool(node.right.accept(self))

        if node.operator == "OR":
            # Short-circuit: if left is True, don't evaluate right.
            if left_result:
                return True
            return bool(node.right.accept(self))

        raise EvaluationError(f"Unknown logical operator: '{node.operator}'")

    def visit_not(self, node: NotNode) -> bool:
        """Evaluate logical negation."""
        result = node.operand.accept(self)
        return not bool(result)

    def visit_membership(self, node: MembershipNode) -> bool:
        """Evaluate an IN membership test."""
        target = node.target.accept(self)
        values = [v.accept(self) for v in node.values]
        return target in values

    def visit_string_op(self, node: StringOpNode) -> bool:
        """Evaluate a string operation (CONTAINS, STARTS_WITH, ENDS_WITH)."""
        left = node.left.accept(self)
        right = node.right.accept(self)
        op = self._operators.get_string_op(node.operator)
        return op.evaluate(left, right)

    def visit_group(self, node: GroupNode) -> Any:
        """Evaluate the inner expression (unwrap the group)."""
        return node.expression.accept(self)
