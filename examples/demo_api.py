"""Quick demo: FastAPI REST API testing using TestClient."""

from fastapi.testclient import TestClient

from rules_engine.api.app import create_app
from rules_engine.storage.sqlite_repository import SQLiteRuleRepository

# 1. Initialize API with SQLite in-memory repo
repo = SQLiteRuleRepository(":memory:")
app = create_app(repository=repo)
client = TestClient(app)

print(f"\n{'='*65}")
print("1. One-Shot Expression Evaluation (/evaluate)")
print(f"{'='*65}")
resp = client.post(
    "/evaluate",
    json={
        "expression": 'age >= 18 AND country == "India"',
        "context": {"age": 25, "country": "India"},
    },
)
print("HTTP Response:", resp.status_code, resp.json())

print(f"\n{'='*65}")
print("2. Expression Validation & Variable Extraction (/validate)")
print(f"{'='*65}")
resp = client.post(
    "/validate",
    json={"expression": 'user.age >= 18 AND user.country IN ["India", "USA"]'},
)
print("HTTP Response:", resp.status_code, resp.json())

print(f"\n{'='*65}")
print("3. Explanation Mode Trace (/explain)")
print(f"{'='*65}")
resp = client.post(
    "/explain",
    json={
        "expression": 'age >= 18 AND country == "India"',
        "context": {"age": 20, "country": "USA"},
    },
)
print("HTTP Response:", resp.status_code)
print(resp.json()["ascii_trace"])

print(f"\n{'='*65}")
print("4. Rule Management CRUD (/rules)")
print(f"{'='*65}")
client.post("/rules", json={"id": "r1", "expression": "age >= 18", "priority": 10})
client.post("/rules", json={"id": "r2", "expression": 'country == "India"', "priority": 5})

list_resp = client.get("/rules")
print("Stored Rules in SQLite:", list_resp.json())

eval_set_resp = client.post(
    "/rules/evaluate-set",
    json={"context": {"age": 20, "country": "India"}},
)
print("\nBatch Evaluation Result:", eval_set_resp.json())
