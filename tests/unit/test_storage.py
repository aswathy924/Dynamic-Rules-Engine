"""
Unit Tests for SQLite Persistence & Repository Pattern
======================================================

Tests for rule persistence, retrieval, updating, priority ordering,
deletion, and RuleSet generation in both in-memory and disk-backed SQLite databases.
"""

from __future__ import annotations

from pathlib import Path
import tempfile

import pytest

from rules_engine.exceptions import ValidationError
from rules_engine.rules import Rule, RuleEngine
from rules_engine.storage import SQLiteRuleRepository


class TestSQLiteRuleRepository:

    def test_in_memory_save_and_get(self):
        repo = SQLiteRuleRepository(":memory:")
        rule = Rule(
            id="adult_rule",
            expression="age >= 18",
            description="Must be an adult",
            priority=10,
        )
        saved = repo.save(rule)
        assert saved.id == "adult_rule"

        retrieved = repo.get("adult_rule")
        assert retrieved is not None
        assert retrieved.id == "adult_rule"
        assert retrieved.expression == "age >= 18"
        assert retrieved.description == "Must be an adult"
        assert retrieved.priority == 10

    def test_get_nonexistent_returns_none(self):
        repo = SQLiteRuleRepository(":memory:")
        assert repo.get("unknown_id") is None

    def test_update_existing_rule(self):
        repo = SQLiteRuleRepository(":memory:")
        rule = Rule(id="r1", expression="score > 50", priority=5)
        repo.save(rule)

        updated_rule = Rule(id="r1", expression="score > 90", priority=50)
        repo.save(updated_rule)

        retrieved = repo.get("r1")
        assert retrieved is not None
        assert retrieved.expression == "score > 90"
        assert retrieved.priority == 50

    def test_save_invalid_rule_raises_validation_error(self):
        repo = SQLiteRuleRepository(":memory:")
        invalid_rule = Rule(id="bad_rule", expression="score >=")
        with pytest.raises(ValidationError, match="Invalid rule"):
            repo.save(invalid_rule)

    def test_delete_rule(self):
        repo = SQLiteRuleRepository(":memory:")
        repo.save(Rule(id="r1", expression="age >= 18"))
        assert repo.get("r1") is not None

        deleted = repo.delete("r1")
        assert deleted is True
        assert repo.get("r1") is None

        # Deleting non-existent returns False
        assert repo.delete("r1") is False

    def test_list_all_sorted_by_priority(self):
        repo = SQLiteRuleRepository(":memory:")
        repo.save(Rule(id="low", expression="x == 1", priority=1))
        repo.save(Rule(id="high", expression="x == 2", priority=100))
        repo.save(Rule(id="mid", expression="x == 3", priority=50))

        rules = repo.list_all()
        assert [r.id for r in rules] == ["high", "mid", "low"]

    def test_to_ruleset_and_execute(self):
        repo = SQLiteRuleRepository(":memory:")
        repo.save(Rule(id="r1", expression="age >= 18", priority=10))
        repo.save(Rule(id="r2", expression='country == "India"', priority=5))

        ruleset = repo.to_ruleset()
        assert len(ruleset) == 2

        engine = RuleEngine()
        result = engine.evaluate_ruleset(ruleset, {"age": 20, "country": "India"})
        assert result.matched_count == 2

    def test_disk_persisted_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_file = Path(temp_dir) / "test_rules.db"

            # 1. Initialize and save rule
            repo1 = SQLiteRuleRepository(str(db_file))
            repo1.save(Rule(id="disk_r1", expression="score >= 100", depends_on=["prereq"]))
            repo1.close()

            # 2. Re-open database from disk file
            repo2 = SQLiteRuleRepository(str(db_file))
            retrieved = repo2.get("disk_r1")
            assert retrieved is not None
            assert retrieved.id == "disk_r1"
            assert retrieved.expression == "score >= 100"
            assert retrieved.depends_on == ["prereq"]
            repo2.close()
