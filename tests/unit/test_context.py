"""
EvaluationContext Unit Tests
============================

Tests for variable resolution: simple keys, dotted paths, missing keys,
intermediate non-dict values, has() helper.
"""

from __future__ import annotations

import pytest

from rules_engine.context import EvaluationContext
from rules_engine.exceptions import EvaluationError


class TestSimpleResolution:

    def test_resolve_string(self):
        ctx = EvaluationContext({"name": "Alice"})
        assert ctx.resolve("name") == "Alice"

    def test_resolve_integer(self):
        ctx = EvaluationContext({"age": 25})
        assert ctx.resolve("age") == 25

    def test_resolve_boolean(self):
        ctx = EvaluationContext({"verified": True})
        assert ctx.resolve("verified") is True

    def test_resolve_none(self):
        ctx = EvaluationContext({"value": None})
        assert ctx.resolve("value") is None

    def test_resolve_list(self):
        ctx = EvaluationContext({"tags": ["a", "b"]})
        assert ctx.resolve("tags") == ["a", "b"]

    def test_missing_key_raises_error(self):
        ctx = EvaluationContext({"age": 25})
        with pytest.raises(EvaluationError, match="Undefined variable.*'name'"):
            ctx.resolve("name")

    def test_error_shows_available_keys(self):
        ctx = EvaluationContext({"age": 25, "name": "Alice"})
        with pytest.raises(EvaluationError, match="Available keys.*age.*name"):
            ctx.resolve("email")


class TestDottedPathResolution:

    def test_one_level_deep(self):
        ctx = EvaluationContext({"user": {"age": 25}})
        assert ctx.resolve("user.age") == 25

    def test_two_levels_deep(self):
        ctx = EvaluationContext({"user": {"address": {"country": "India"}}})
        assert ctx.resolve("user.address.country") == "India"

    def test_missing_intermediate_key(self):
        ctx = EvaluationContext({"user": {"name": "Alice"}})
        with pytest.raises(EvaluationError, match="Undefined variable.*'user.age'"):
            ctx.resolve("user.age")

    def test_missing_deep_key(self):
        ctx = EvaluationContext({"user": {"address": {"city": "Delhi"}}})
        with pytest.raises(EvaluationError, match="Undefined variable.*'user.address.country'"):
            ctx.resolve("user.address.country")

    def test_intermediate_not_dict(self):
        ctx = EvaluationContext({"user": "not_a_dict"})
        with pytest.raises(EvaluationError, match="non-dict.*str"):
            ctx.resolve("user.age")

    def test_intermediate_none(self):
        ctx = EvaluationContext({"user": None})
        with pytest.raises(EvaluationError, match="non-dict.*NoneType"):
            ctx.resolve("user.age")


class TestHasMethod:

    def test_has_existing_key(self):
        ctx = EvaluationContext({"age": 25})
        assert ctx.has("age") is True

    def test_has_missing_key(self):
        ctx = EvaluationContext({"age": 25})
        assert ctx.has("name") is False

    def test_has_dotted_path(self):
        ctx = EvaluationContext({"user": {"age": 25}})
        assert ctx.has("user.age") is True
        assert ctx.has("user.name") is False

    def test_has_with_none_value(self):
        ctx = EvaluationContext({"value": None})
        assert ctx.has("value") is True


class TestRepr:

    def test_repr_shows_keys(self):
        ctx = EvaluationContext({"b": 2, "a": 1})
        assert repr(ctx) == "EvaluationContext(keys=['a', 'b'])"


class TestEmptyContext:

    def test_empty_context_raises_on_any_key(self):
        ctx = EvaluationContext({})
        with pytest.raises(EvaluationError, match="Undefined variable"):
            ctx.resolve("anything")

    def test_empty_context_has_returns_false(self):
        ctx = EvaluationContext({})
        assert ctx.has("anything") is False
