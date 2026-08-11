"""
SQLite Rule Repository
======================

Production-grade SQLite implementation of :class:`RuleRepository`.
Supports in-memory (``:memory:``) and persistent disk-based databases.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import sqlite3

from rules_engine.rules.rule import Rule
from rules_engine.storage.repository import RuleRepository
from rules_engine.validation.validator import RuleValidator


class SQLiteRuleRepository(RuleRepository):
    """SQLite-backed implementation of :class:`RuleRepository`.

    Usage::

        repo = SQLiteRuleRepository("rules.db")
        repo.save(Rule(id="r1", expression="age >= 18"))
        rule = repo.get("r1")
    """

    def __init__(self, db_path: str = ":memory:") -> None:
        self._db_path = db_path
        self._validator = RuleValidator()
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        if self._conn:
            self._conn.close()

    def _get_connection(self) -> sqlite3.Connection:
        """Return the active SQLite database connection."""
        return self._conn

    def _init_db(self) -> None:
        """Initialize the rules table schema if it does not exist."""
        conn = self._get_connection()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rules (
                id TEXT PRIMARY KEY,
                expression TEXT NOT NULL,
                description TEXT DEFAULT '',
                priority INTEGER DEFAULT 0,
                depends_on TEXT DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

    def save(self, rule: Rule) -> Rule:
        """Save (insert or update) a rule in SQLite.

        Validates the rule before persisting.

        Raises:
            ValidationError: If the rule fails static validation.
        """
        val_res = self._validator.validate_rule(rule)
        if not val_res.is_valid:
            from rules_engine.exceptions import ValidationError
            raise ValidationError(f"Invalid rule: {', '.join(val_res.errors)}")

        now_iso = datetime.now(timezone.utc).isoformat()
        depends_json = json.dumps(rule.depends_on)

        conn = self._get_connection()
        # Check if exists to preserve created_at
        cur = conn.execute("SELECT created_at FROM rules WHERE id = ?", (rule.id,))
        row = cur.fetchone()

        if row is None:
            conn.execute(
                """
                INSERT INTO rules (id, expression, description, priority, depends_on, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (rule.id, rule.expression, rule.description, rule.priority, depends_json, now_iso, now_iso),
            )
        else:
            conn.execute(
                """
                UPDATE rules
                SET expression = ?, description = ?, priority = ?, depends_on = ?, updated_at = ?
                WHERE id = ?
                """,
                (rule.expression, rule.description, rule.priority, depends_json, now_iso, rule.id),
            )
        conn.commit()
        return rule

    def get(self, rule_id: str) -> Rule | None:
        """Retrieve a rule by ID."""
        conn = self._get_connection()
        cur = conn.execute("SELECT * FROM rules WHERE id = ?", (rule_id,))
        row = cur.fetchone()
        if row is None:
            return None
        return self._row_to_rule(row)

    def list_all(self) -> list[Rule]:
        """Fetch all stored rules sorted by priority descending."""
        conn = self._get_connection()
        cur = conn.execute("SELECT * FROM rules ORDER BY priority DESC, id ASC")
        rows = cur.fetchall()
        return [self._row_to_rule(row) for row in rows]

    def delete(self, rule_id: str) -> bool:
        """Delete a rule by ID."""
        conn = self._get_connection()
        cur = conn.execute("DELETE FROM rules WHERE id = ?", (rule_id,))
        conn.commit()
        return cur.rowcount > 0

    def _row_to_rule(self, row: sqlite3.Row) -> Rule:
        """Convert a database row into a Rule instance."""
        depends_on = json.loads(row["depends_on"]) if row["depends_on"] else []
        return Rule(
            id=row["id"],
            expression=row["expression"],
            description=row["description"] or "",
            priority=row["priority"],
            depends_on=depends_on,
        )
