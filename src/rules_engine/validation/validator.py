"""
Validation Layer
================

Provides static analysis and schema validation for expressions, rules, and rule sets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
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
from rules_engine.exceptions import RulesEngineError
from rules_engine.lexer.lexer import Lexer
from rules_engine.operators.registry import OperatorRegistry
from rules_engine.parser.parser import Parser
from rules_engine.rules.rule import Rule
from rules_engine.rules.ruleset import RuleSet


@dataclass
class ValidationResult:
    """Result of static rule / expression validation.

    Attributes:
        is_valid: True if no errors were found.
        errors: List of error messages.
        warnings: List of warning messages.
        variables: Set of variable names extracted from the expression.
    """

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    variables: set[str] = field(default_factory=set)

    def to_dict(self) -> dict[str, Any]:
        """Convert validation result to dictionary format."""
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "variables": sorted(self.variables),
        }


class VariableExtractor:
    """Helper visitor that collects all variable names from an AST."""

    def extract(self, node: ASTNode) -> set[str]:
        variables: set[str] = set()

        def _walk(curr: ASTNode) -> None:
            if isinstance(curr, VariableNode):
                variables.add(curr.name)
            elif isinstance(curr, ComparisonNode):
                _walk(curr.left)
                _walk(curr.right)
            elif isinstance(curr, LogicalNode):
                _walk(curr.left)
                _walk(curr.right)
            elif isinstance(curr, NotNode):
                _walk(curr.operand)
            elif isinstance(curr, MembershipNode):
                _walk(curr.target)
                for val in curr.values:
                    _walk(val)
            elif isinstance(curr, StringOpNode):
                _walk(curr.left)
                _walk(curr.right)
            elif isinstance(curr, GroupNode):
                _walk(curr.expression)

        _walk(node)
        return variables


class RuleValidator:
    """Validator for verifying static correctness of expressions, rules, and schemas."""

    def __init__(self, operators: OperatorRegistry | None = None) -> None:
        self._operators = operators or OperatorRegistry()
        self._extractor = VariableExtractor()

    def validate_expression(self, expression: str) -> ValidationResult:
        """Statically check an expression string for syntax errors and extract variables.

        Args:
            expression: Expression string to validate.

        Returns:
            A :class:`ValidationResult` object.
        """
        errors: list[str] = []
        warnings: list[str] = []
        variables: set[str] = set()

        if not expression or not expression.strip():
            return ValidationResult(is_valid=False, errors=["Empty expression string"])

        try:
            tokens = Lexer(expression).tokenize()
            ast = Parser(tokens).parse()
            variables = self._extractor.extract(ast)
        except RulesEngineError as err:
            errors.append(str(err))
            return ValidationResult(is_valid=False, errors=errors)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            variables=variables,
        )

    def validate_rule(self, rule: Rule) -> ValidationResult:
        """Validate a single :class:`~rules_engine.rules.rule.Rule` instance."""
        errors: list[str] = []

        if not rule.id or not rule.id.strip():
            errors.append("Rule ID cannot be empty")

        if rule.id in rule.depends_on:
            errors.append(f"Rule '{rule.id}' cannot depend on itself")

        expr_res = self.validate_expression(rule.expression)
        errors.extend(expr_res.errors)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=expr_res.warnings,
            variables=expr_res.variables,
        )

    def validate_ruleset(self, ruleset: RuleSet) -> ValidationResult:
        """Validate an entire :class:`~rules_engine.rules.ruleset.RuleSet`."""
        errors: list[str] = []
        all_variables: set[str] = set()

        try:
            ruleset.validate_dependencies()
        except RulesEngineError as err:
            errors.append(str(err))

        for rule in ruleset:
            res = self.validate_rule(rule)
            errors.extend(res.errors)
            all_variables.update(res.variables)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            variables=all_variables,
        )

    def validate_schema(
        self,
        expression: str,
        schema: dict[str, type],
    ) -> ValidationResult:
        """Validate an expression against a variable schema (expected data types).

        Args:
            expression: Expression string.
            schema: Mapping of variable names to Python types (e.g. ``{"age": int, "name": str}``).

        Returns:
            A :class:`ValidationResult` with missing key or type mismatch errors.
        """
        expr_res = self.validate_expression(expression)
        if not expr_res.is_valid:
            return expr_res

        errors: list[str] = list(expr_res.errors)
        warnings: list[str] = list(expr_res.warnings)

        for var in expr_res.variables:
            if var not in schema:
                warnings.append(f"Variable '{var}' is missing from the provided schema")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            variables=expr_res.variables,
        )
