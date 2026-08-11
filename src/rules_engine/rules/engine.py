"""
RuleEngine
==========

Orchestrates batch rule evaluation, priority sorting, dependency chaining,
and error handling.
"""

from __future__ import annotations

import time
from typing import Any

from rules_engine.context import EvaluationContext
from rules_engine.evaluator import Evaluator
from rules_engine.exceptions import RulesEngineError
from rules_engine.operators import OperatorRegistry
from rules_engine.rules.result import RuleResult, RuleSetResult
from rules_engine.rules.rule import Rule
from rules_engine.rules.ruleset import RuleSet


class RuleEngine:
    """Core orchestrator for evaluating single rules or sets of rules.

    Supports dependency chaining, priority evaluation order, and early stopping.

    Usage::

        engine = RuleEngine()
        result = engine.evaluate_rule(rule, {"age": 25})
        set_result = engine.evaluate_ruleset(ruleset, {"age": 25})
    """

    def __init__(self, operators: OperatorRegistry | None = None) -> None:
        self._operators = operators or OperatorRegistry()

    def evaluate_rule(
        self,
        rule: Rule,
        context: EvaluationContext | dict[str, Any],
    ) -> RuleResult:
        """Evaluate a single rule against a data context.

        Args:
            rule: The :class:`Rule` to evaluate.
            context: Data context (dict or :class:`EvaluationContext`).

        Returns:
            A :class:`RuleResult` containing match status, duration, and details.
        """
        eval_ctx = (
            context
            if isinstance(context, EvaluationContext)
            else EvaluationContext(context)
        )

        start_time = time.perf_counter()
        try:
            ast = rule.compile()
            evaluator = Evaluator(eval_ctx, self._operators)
            matched = evaluator.evaluate(ast)
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0

            return RuleResult(
                rule_id=rule.id,
                matched=matched,
                execution_time_ms=elapsed_ms,
                details={"expression": rule.expression},
            )
        except RulesEngineError as err:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            return RuleResult(
                rule_id=rule.id,
                matched=False,
                error=str(err),
                execution_time_ms=elapsed_ms,
                details={"expression": rule.expression},
            )
        except Exception as err:  # Catch unexpected errors gracefully
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            return RuleResult(
                rule_id=rule.id,
                matched=False,
                error=f"Unexpected error: {err}",
                execution_time_ms=elapsed_ms,
                details={"expression": rule.expression},
            )

    def evaluate_ruleset(
        self,
        ruleset: RuleSet,
        context: EvaluationContext | dict[str, Any],
        stop_on_first_match: bool = False,
        enable_chaining: bool = True,
    ) -> RuleSetResult:
        """Evaluate a set of rules in priority order.

        Args:
            ruleset: The :class:`RuleSet` to evaluate.
            context: Data context for variable resolution.
            stop_on_first_match: If True, evaluation stops immediately after the first rule matches.
            enable_chaining: If True, respects rule dependencies (rules are skipped if their prerequisites fail).

        Returns:
            A :class:`RuleSetResult` summarizing all evaluated rules.
        """
        if enable_chaining:
            ruleset.validate_dependencies()

        eval_ctx = (
            context
            if isinstance(context, EvaluationContext)
            else EvaluationContext(context)
        )

        total_start = time.perf_counter()
        all_results: list[RuleResult] = []
        matched_results: list[RuleResult] = []
        matched_map: dict[str, bool] = {}

        for rule in ruleset.get_sorted_rules():
            # Handle dependency chaining
            if enable_chaining and rule.depends_on:
                unmet = [dep for dep in rule.depends_on if not matched_map.get(dep, False)]
                if unmet:
                    res = RuleResult(
                        rule_id=rule.id,
                        matched=False,
                        execution_time_ms=0.0,
                        details={
                            "expression": rule.expression,
                            "skipped_reason": f"Unmet dependencies: {', '.join(unmet)}",
                        },
                    )
                    all_results.append(res)
                    matched_map[rule.id] = False
                    continue

            res = self.evaluate_rule(rule, eval_ctx)
            all_results.append(res)
            matched_map[rule.id] = res.matched

            if res.matched:
                matched_results.append(res)
                if stop_on_first_match:
                    break

        total_elapsed_ms = (time.perf_counter() - total_start) * 1000.0

        return RuleSetResult(
            matched_rules=matched_results,
            all_results=all_results,
            total_rules=len(all_results),
            matched_count=len(matched_results),
            execution_time_ms=total_elapsed_ms,
        )
