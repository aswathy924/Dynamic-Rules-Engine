"""
FastAPI REST API Integration Tests
==================================

Integration tests for all FastAPI endpoints using TestClient.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from rules_engine.api.app import create_app
from rules_engine.storage.sqlite_repository import SQLiteRuleRepository


@pytest.fixture
def client():
    """Return a TestClient bound to a fresh in-memory database."""
    repo = SQLiteRuleRepository(":memory:")
    app = create_app(repository=repo)
    return TestClient(app)


class TestDashboardEndpoint:

    def test_root_endpoint(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["dashboard"] == "/dashboard"

    def test_dashboard_endpoint_returns_html(self, client):
        resp = client.get("/dashboard")
        assert resp.status_code == 200
        assert "text/html" in resp.headers["content-type"]
        assert "Dynamic Rules Engine" in resp.text


class TestEvaluateEndpoint:

    def test_evaluate_success_matched(self, client):
        resp = client.post(
            "/evaluate",
            json={
                "expression": 'age >= 18 AND country == "India"',
                "context": {"age": 25, "country": "India"},
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["matched"] is True
        assert "execution_time_ms" in data

    def test_evaluate_syntax_error_returns_400(self, client):
        resp = client.post(
            "/evaluate",
            json={"expression": "age >=", "context": {"age": 25}},
        )
        assert resp.status_code == 400
        assert "Syntax error" in resp.json()["detail"]


class TestValidateEndpoint:

    def test_validate_valid_expression(self, client):
        resp = client.post(
            "/validate",
            json={"expression": 'age >= 18 AND country == "India"'},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_valid"] is True
        assert data["variables"] == ["age", "country"]

    def test_validate_invalid_expression(self, client):
        resp = client.post("/validate", json={"expression": "age >="})
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_valid"] is False
        assert len(data["errors"]) > 0


class TestExplainEndpoint:

    def test_explain_expression(self, client):
        resp = client.post(
            "/explain",
            json={
                "expression": 'age >= 18 AND country == "India"',
                "context": {"age": 20, "country": "USA"},
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["matched"] is False
        assert "ascii_trace" in data
        assert "tree" in data


class TestRulesCRUDEndpoints:

    def test_create_and_get_rule(self, client):
        create_resp = client.post(
            "/rules",
            json={
                "id": "r1",
                "expression": "age >= 18",
                "description": "Adult check",
                "priority": 10,
            },
        )
        assert create_resp.status_code == 201
        assert create_resp.json()["id"] == "r1"

        get_resp = client.get("/rules/r1")
        assert get_resp.status_code == 200
        assert get_resp.json()["id"] == "r1"

    def test_list_rules_sorted_by_priority(self, client):
        client.post("/rules", json={"id": "r_low", "expression": "x == 1", "priority": 1})
        client.post("/rules", json={"id": "r_high", "expression": "x == 2", "priority": 100})

        list_resp = client.get("/rules")
        assert list_resp.status_code == 200
        rules = list_resp.json()
        assert [r["id"] for r in rules] == ["r_high", "r_low"]

    def test_get_nonexistent_rule_returns_404(self, client):
        resp = client.get("/rules/missing")
        assert resp.status_code == 404

    def test_delete_rule(self, client):
        client.post("/rules", json={"id": "r1", "expression": "age >= 18"})
        del_resp = client.delete("/rules/r1")
        assert del_resp.status_code == 204

        get_resp = client.get("/rules/r1")
        assert get_resp.status_code == 404


class TestExecutionEndpoints:

    def test_evaluate_single_stored_rule(self, client):
        client.post("/rules", json={"id": "r1", "expression": "age >= 18"})
        resp = client.post("/rules/r1/evaluate", json={"age": 25})
        assert resp.status_code == 200
        assert resp.json()["matched"] is True

    def test_evaluate_batch_ruleset(self, client):
        client.post("/rules", json={"id": "r1", "expression": "age >= 18", "priority": 10})
        client.post("/rules", json={"id": "r2", "expression": 'country == "India"', "priority": 5})

        resp = client.post("/rules/evaluate-set", json={"context": {"age": 20, "country": "India"}})
        assert resp.status_code == 200
        data = resp.json()
        assert data["matched_count"] == 2
        assert data["total_rules"] == 2


class TestTokenizeEndpoint:

    def test_tokenize_returns_tokens(self, client):
        resp = client.post("/tokenize", json={"expression": 'age >= 18 AND country == "India"'})
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] > 0
        assert len(data["tokens"]) == data["count"]

    def test_tokenize_token_fields(self, client):
        resp = client.post("/tokenize", json={"expression": "x == 42"})
        assert resp.status_code == 200
        tokens = resp.json()["tokens"]
        # Every token must have required fields
        for tok in tokens:
            assert "type" in tok
            assert "value" in tok
            assert "line" in tok
            assert "column" in tok

    def test_tokenize_excludes_eof(self, client):
        resp = client.post("/tokenize", json={"expression": "x == 1"})
        assert resp.status_code == 200
        token_types = [t["type"] for t in resp.json()["tokens"]]
        assert "EOF" not in token_types

    def test_tokenize_invalid_expression_returns_400(self, client):
        resp = client.post("/tokenize", json={"expression": "age @ 18"})
        assert resp.status_code == 400
