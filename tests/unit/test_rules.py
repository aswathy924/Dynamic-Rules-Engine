"""
Unit Tests for Rule, RuleSet, and RuleEngine Abstractions
=========================================================

Tests for rule definitions, rule set sorting & cycle detection, rule engine
evaluation, structured outputs, and rule dependency chaining.
"""

from __future__ import annotations

import pytest

from rules_engine.exceptions import ValidationError
from rules_engine.rules import Rule, RuleEngine, RuleResult, RuleSet, RuleSetResult


# =====================================================================
# 1. Rule class tests
# =====================================================================

class TestRuleModel:

    def test_rule_initialization(self):
        rule = Rule(
            id="rule_1",
            expression="age >= 18",
            description="Adult check",
            priority=10,
            depends_on=["prereq_1"],
        )
        assert rule.id == "rule_1"
        assert rule.expression == "age >= 18"
        assert rule.description == "Adult check"
        assert rule.priority == 10
        assert rule.depends_on == ["prereq_1"]
        assert rule._ast is None

    def test_rule_compile_caches_ast(self):
        rule = Rule(id="r1", expression="age >= 18")
        ast1 = rule.compile()
        assert ast1 is not None
        assert rule._ast is ast1
        # Second call should return cached AST
        ast2 = rule.ast
        assert ast2 is ast1

    def test_rule_to_dict_and_from_dict(self):
        rule = Rule(
            id="r1",
            expression="country == 'India'",
            description="India check",
            priority=5,
            depends_on=["r0"],
        )
        data = rule.to_dict()
        assert data == {
            "id": "r1",
            "expression": "country == 'India'",
            "description": "India check",
            "priority": 5,
            "depends_on": ["r0"],
        }
        reconstructed = Rule.from_dict(data)
        assert reconstructed.id == rule.id
        assert reconstructed.expression == rule.expression
        assert reconstructed.priority == rule.priority
        assert reconstructed.depends_on == rule.depends_on


# =====================================================================
# 2. RuleSet tests
# =====================================================================

class TestRuleSet:

    def test_add_and_get_rule(self):
        rs = RuleSet()
        rule = Rule(id="r1", expression="x > 0")
        rs.add_rule(rule)
        assert len(rs) == 1
        assert rs.get_rule("r1") is rule
        assert rs.has_rule("r1") is True

    def test_duplicate_rule_id_raises_validation_error(self):
        rs = RuleSet()
        rs.add_rule(Rule(id="r1", expression="x > 0"))
        with pytest.raises(ValidationError, match="Duplicate rule ID: 'r1'"):
            rs.add_rule(Rule(id="r1", expression="y > 0"))

    def test_remove_rule(self):
        rs = RuleSet()
        rs.add_rule(Rule(id="r1", expression="x > 0"))
        rs.remove_rule("r1")
        assert len(rs) == 0
        assert rs.has_rule("r1") is False

    def test_remove_nonexistent_rule_raises(self):
        rs = RuleSet()
        with pytest.raises(ValidationError, match="not found"):
            rs.remove_rule("r99")

    def test_get_sorted_rules_by_priority(self):
        rs = RuleSet([
            Rule(id="r_low", expression="a == 1", priority=1),
            Rule(id="r_high", expression="b == 2", priority=100),
            Rule(id="r_mid", expression="c == 3", priority=50),
        ])
        sorted_rules = rs.get_sorted_rules()
        assert [r.id for r in sorted_rules] == ["r_high", "r_mid", "r_low"]

    def test_missing_dependency_raises_validation_error(self):
        rs = RuleSet([
            Rule(id="r2", expression="b == 2", depends_on=["r_missing"]),
        ])
        with pytest.raises(ValidationError, match="depends on unknown rule 'r_missing'"):
            rs.validate_dependencies()

    def test_circular_dependency_raises_validation_error(self):
        rs = RuleSet([
            Rule(id="r1", expression="a == 1", depends_on=["r2"]),
            Rule(id="r2", expression="b == 2", depends_on=["r1"]),
        ])
        with pytest.raises(ValidationError, match="Circular rule dependency detected"):
            rs.validate_dependencies()


# =====================================================================
# 3. RuleEngine tests
# =====================================================================

class TestRuleEngine:

    def test_evaluate_single_rule_matched(self):
        engine = RuleEngine()
        rule = Rule(id="adult", expression="age >= 18")
        result = engine.evaluate_rule(rule, {"age": 20})
        assert isinstance(result, RuleResult)
        assert result.rule_id == "adult"
        assert result.matched is True
        assert result.error is None
        assert result.execution_time_ms >= 0.0

    def test_evaluate_single_rule_not_matched(self):
        engine = RuleEngine()
        rule = Rule(id="adult", expression="age >= 18")
        result = engine.evaluate_rule(rule, {"age": 16})
        assert result.matched is False
        assert result.error is None

    def test_evaluate_single_rule_with_error(self):
        engine = RuleEngine()
        rule = Rule(id="bad", expression="age >= 18 AND missing_var > 0")
        result = engine.evaluate_rule(rule, {"age": 20})
        assert result.matched is False
        assert result.error is not None
        assert "Undefined variable" in result.error

    def test_evaluate_ruleset_priority_order(self):
        engine = RuleEngine()
        rs = RuleSet([
            Rule(id="r_low", expression="score >= 50", priority=10),
            Rule(id="r_high", expression="score >= 90", priority=100),
        ])
        res = engine.evaluate_ruleset(rs, {"score": 95})
        assert isinstance(res, RuleSetResult)
        assert res.total_rules == 2
        assert res.matched_count == 2
        assert [r.rule_id for r in res.all_results] == ["r_high", "r_low"]

    def test_evaluate_ruleset_stop_on_first_match(self):
        engine = RuleEngine()
        rs = RuleSet([
            Rule(id="r1", expression="age >= 10", priority=100),
            Rule(id="r2", expression="age >= 18", priority=50),
        ])
        res = engine.evaluate_ruleset(rs, {"age": 25}, stop_on_first_match=True)
        assert res.total_rules == 1
        assert res.matched_count == 1
        assert res.all_results[0].rule_id == "r1"

    def test_rule_chaining_prerequisite_met(self):
        engine = RuleEngine()
        rs = RuleSet([
            Rule(id="r_base", expression="age >= 18", priority=10),
            Rule(id="r_chained", expression='account_type == "premium"', priority=5, depends_on=["r_base"]),
        ])
        res = engine.evaluate_ruleset(rs, {"age": 20, "account_type": "premium"})
        assert res.matched_count == 2
        assert res.all_results[0].matched is True
        assert res.all_results[1].matched is True

    def test_rule_chaining_prerequisite_unmet_skips_dependent(self):
        engine = RuleEngine()
        rs = RuleSet([
            Rule(id="r_base", expression="age >= 18", priority=10),
            Rule(id="r_chained", expression='account_type == "premium"', priority=5, depends_on=["r_base"]),
        ])
        res = engine.evaluate_ruleset(rs, {"age": 15, "account_type": "premium"})
        assert res.matched_count == 0
        assert res.all_results[0].matched is False
        assert res.all_results[1].matched is False
        assert "Unmet dependencies" in res.all_results[1].details["skipped_reason"]

    def test_result_to_dict_serialization(self):
        engine = RuleEngine()
        rule = Rule(id="r1", expression="x == 1")
        result = engine.evaluate_rule(rule, {"x": 1})
        d = result.to_dict()
        assert d["rule_id"] == "r1"
        assert d["matched"] is True
        assert "execution_time_ms" in d
