"""
Dynamic Rules Engine
====================

A generic rules engine that parses human-readable expressions into an AST
and evaluates them against structured data.
"""

from __future__ import annotations

from typing import Any

from rules_engine.explanation import Explainer, ExplanationTree
from rules_engine.rules import Rule, RuleEngine, RuleResult, RuleSet, RuleSetResult
from rules_engine.storage import RuleRepository, SQLiteRuleRepository
from rules_engine.validation import RuleValidator, ValidationResult

__version__ = "0.1.0"

__all__ = [
    "Explainer",
    "ExplanationTree",
    "Rule",
    "RuleEngine",
    "RuleRepository",
    "RuleResult",
    "RuleSet",
    "RuleSetResult",
    "RuleValidator",
    "SQLiteRuleRepository",
    "ValidationResult",
    "evaluate",
    "explain",
    "validate",
]


def evaluate(expression: str, context: dict[str, Any]) -> bool:
    """Evaluate an expression against a data context.

    This is the primary convenience function for one-shot evaluation.
    It wires up the full pipeline: lexer → parser → evaluator.
    """
    from rules_engine.context import EvaluationContext
    from rules_engine.evaluator import Evaluator
    from rules_engine.lexer import Lexer
    from rules_engine.operators import OperatorRegistry
    from rules_engine.parser import Parser

    tokens = Lexer(expression).tokenize()
    ast = Parser(tokens).parse()
    ctx = EvaluationContext(context)
    evaluator = Evaluator(ctx, OperatorRegistry())
    return evaluator.evaluate(ast)


def explain(expression: str, context: dict[str, Any]) -> ExplanationTree:
    """Generate a step-by-step trace and explanation of expression evaluation.

    Args:
        expression: Expression string.
        context: Data context for variable resolution.

    Returns:
        An :class:`~rules_engine.explanation.nodes.ExplanationTree`.
    """
    from rules_engine.context import EvaluationContext
    from rules_engine.lexer import Lexer
    from rules_engine.operators import OperatorRegistry
    from rules_engine.parser import Parser

    tokens = Lexer(expression).tokenize()
    ast = Parser(tokens).parse()
    ctx = EvaluationContext(context)
    explainer = Explainer(ctx, OperatorRegistry())
    return explainer.explain(ast)


def validate(expression: str, schema: dict[str, type] | None = None) -> ValidationResult:
    """Statically validate an expression string and optionally check against a type schema.

    Args:
        expression: Expression string.
        schema: Optional mapping of variable names to expected Python types.

    Returns:
        A :class:`~rules_engine.validation.validator.ValidationResult`.
    """
    validator = RuleValidator()
    if schema is not None:
        return validator.validate_schema(expression, schema)
    return validator.validate_expression(expression)

