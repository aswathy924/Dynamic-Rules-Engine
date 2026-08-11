"""
Validation Package
==================

Public API for rule and expression validation:

    from rules_engine.validation import RuleValidator, ValidationResult
"""

from rules_engine.validation.validator import RuleValidator, ValidationResult

__all__ = [
    "RuleValidator",
    "ValidationResult",
]
