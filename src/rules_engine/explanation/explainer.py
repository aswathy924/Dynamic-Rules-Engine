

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
from rules_engine.explanation.nodes import ExplanationNode, ExplanationTree
from rules_engine.operators import OperatorRegistry


class Explainer(ASTVisitor):
    """AST visitor that evaluates expression nodes while capturing trace metadata.

    Usage::

        explainer = Explainer(context)
        tree = explainer.explain(ast_node)
        print(tree.format_ascii())
    """

    def __init__(
        self,
        context: EvaluationContext,
        operators: OperatorRegistry | None = None,
    ) -> None:
        self._context = context
        self._operators = operators or OperatorRegistry()

    def explain(self, node: ASTNode) -> ExplanationTree:
        """Trace evaluation of *node* and return an :class:`ExplanationTree`."""
        root_node = node.accept(self)
        final_result = bool(root_node.result)
        return ExplanationTree(root=root_node, final_result=final_result)

    def visit_literal(self, node: LiteralNode) -> ExplanationNode:
        return ExplanationNode(
            expression=f"Literal({node.value!r})",
            result=node.value,
            detail=f"value = {node.value!r}",
        )

    def visit_variable(self, node: VariableNode) -> ExplanationNode:
        val = self._context.resolve(node.name)
        return ExplanationNode(
            expression=f"Variable({node.name})",
            result=val,
            detail=f"{node.name} = {val!r}",
        )

    def visit_comparison(self, node: ComparisonNode) -> ExplanationNode:
        left_exp = node.left.accept(self)
        right_exp = node.right.accept(self)
        op = self._operators.get_comparison(node.operator)
        res = op.evaluate(left_exp.result, right_exp.result)

        expr_str = f"{node.left!r} {node.operator} {node.right!r}"
        detail_str = f"{left_exp.result!r} {node.operator} {right_exp.result!r}"
        return ExplanationNode(
            expression=expr_str,
            result=res,
            detail=detail_str,
            children=[left_exp, right_exp],
        )

    def visit_logical(self, node: LogicalNode) -> ExplanationNode:
        left_exp = node.left.accept(self)
        left_bool = bool(left_exp.result)

        if node.operator == "AND":
            if not left_bool:
                right_exp = ExplanationNode(
                    expression=repr(node.right),
                    result=None,
                    detail="Short-circuited (left branch was False)",
                    skipped=True,
                )
                return ExplanationNode(
                    expression="AND",
                    result=False,
                    detail="AND short-circuited",
                    children=[left_exp, right_exp],
                )
            else:
                right_exp = node.right.accept(self)
                res = bool(right_exp.result)
                return ExplanationNode(
                    expression="AND",
                    result=res,
                    detail=f"both branches evaluated ({left_bool} AND {right_exp.result})",
                    children=[left_exp, right_exp],
                )

        elif node.operator == "OR":
            if left_bool:
                right_exp = ExplanationNode(
                    expression=repr(node.right),
                    result=None,
                    detail="Short-circuited (left branch was True)",
                    skipped=True,
                )
                return ExplanationNode(
                    expression="OR",
                    result=True,
                    detail="OR short-circuited",
                    children=[left_exp, right_exp],
                )
            else:
                right_exp = node.right.accept(self)
                res = bool(right_exp.result)
                return ExplanationNode(
                    expression="OR",
                    result=res,
                    detail=f"both branches evaluated ({left_bool} OR {right_exp.result})",
                    children=[left_exp, right_exp],
                )

        raise ValueError(f"Unknown logical operator: {node.operator}")

    def visit_not(self, node: NotNode) -> ExplanationNode:
        operand_exp = node.operand.accept(self)
        res = not bool(operand_exp.result)
        return ExplanationNode(
            expression="NOT",
            result=res,
            detail=f"NOT ({operand_exp.result!r})",
            children=[operand_exp],
        )

    def visit_membership(self, node: MembershipNode) -> ExplanationNode:
        target_exp = node.target.accept(self)
        values_exp = [v.accept(self) for v in node.values]
        raw_vals = [v.result for v in values_exp]
        res = target_exp.result in raw_vals

        return ExplanationNode(
            expression=f"{node.target!r} IN [...]",
            result=res,
            detail=f"{target_exp.result!r} IN {raw_vals!r}",
            children=[target_exp] + values_exp,
        )

    def visit_string_op(self, node: StringOpNode) -> ExplanationNode:
        left_exp = node.left.accept(self)
        right_exp = node.right.accept(self)
        op = self._operators.get_string_op(node.operator)
        res = op.evaluate(left_exp.result, right_exp.result)

        expr_str = f"{node.left!r} {node.operator} {node.right!r}"
        detail_str = f"{left_exp.result!r} {node.operator} {right_exp.result!r}"
        return ExplanationNode(
            expression=expr_str,
            result=res,
            detail=detail_str,
            children=[left_exp, right_exp],
        )

    def visit_group(self, node: GroupNode) -> ExplanationNode:
        inner_exp = node.expression.accept(self)
        return ExplanationNode(
            expression="Group",
            result=inner_exp.result,
            detail="parenthesized group",
            children=[inner_exp],
        )
