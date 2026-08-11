"""
API Package
===========

Public API for the web service layer:

    from rules_engine.api import app, create_app
"""

from rules_engine.api.app import app, create_app

__all__ = ["app", "create_app"]
