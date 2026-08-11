"""
Unit Tests for Validation Layer
===============================

Tests for expression syntax validation, variable extraction, rule validation, and schema checking.
"""

from __future__ import annotations

from rules_engine import validate
from rules_engine.rules import Rule, RuleSet
from rules_engine.validation import RuleValidator, ValidationResult


class TestValidationLayer:

    def test_valid_expression_validation(self):
        res = validate('age >= 18 AND country == "India"')
        assert isinstance(res, ValidationResult)
        assert res.is_valid is True
        assert len(res.errors) == 0
        assert res.variables == {"age", "country"}

    def test_invalid_syntax_validation(self):
        res = validate("age >=")
        assert res.is_valid is False
        assert len(res.errors) > 0

    def test_empty_expression_validation(self):
        res = validate("")
        assert res.is_valid is False
        assert "Empty expression" in res.errors[0]

    def test_variable_extraction_nested(self):
        res = validate('user.age >= 18 AND user.address.country == "India"')
        assert res.is_valid is True
        assert res.variables == {"user.age", "user.address.country"}

    def test_validate_rule(self):
        validator = RuleValidator()
        rule = Rule(id="r1", expression="score >= 100")
        res = validator.validate_rule(rule)
        assert res.is_valid is True
        assert res.variables == {"score"}

    def test_validate_rule_empty_id(self):
        validator = RuleValidator()
        rule = Rule(id="", expression="score >= 100")
        res = validator.validate_rule(rule)
        assert res.is_valid is False
        assert "Rule ID cannot be empty" in res.errors

    def test_validate_rule_self_dependency(self):
        validator = RuleValidator()
        rule = Rule(id="r1", expression="score >= 100", depends_on=["r1"])
        res = validator.validate_rule(rule)
        assert res.is_valid is False
        assert "cannot depend on itself" in res.errors[0]

    def test_validate_ruleset_circular(self):
        validator = RuleValidator()
        rs = RuleSet([
            Rule(id="r1", expression="x > 0", depends_on=["r2"]),
            Rule(id="r2", expression="y > 0", depends_on=["r1"]),
        ])
        res = validator.validate_ruleset(rs)
        assert res.is_valid is False
        assert "Circular rule dependency" in res.errors[0]

    def test_validate_schema_warning_on_missing_var(self):
        schema = {"age": int}
        res = validate('age >= 18 AND country == "India"', schema=schema)
        assert res.is_valid is True
        assert len(res.warnings) == 1
        assert "country" in res.warnings[0]
