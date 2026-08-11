"""
Storage Package
===============

Public API for rule persistence:

    from rules_engine.storage import RuleRepository, SQLiteRuleRepository
"""

from rules_engine.storage.repository import RuleRepository
from rules_engine.storage.sqlite_repository import SQLiteRuleRepository

__all__ = [
    "RuleRepository",
    "SQLiteRuleRepository",
]
