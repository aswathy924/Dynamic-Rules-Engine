"""Quick demo: evaluate expressions against real data."""

from rules_engine import evaluate

examples = [
    {
        "expression": 'age >= 18 AND country == "India" AND account_type == "premium"',
        "context": {"age": 25, "country": "India", "account_type": "premium"},
    },
    {
        "expression": 'age >= 18 AND country == "India" AND account_type == "premium"',
        "context": {"age": 15, "country": "India", "account_type": "basic"},
    },
    {
        "expression": "age < 18 OR NOT verified",
        "context": {"age": 20, "verified": False},
    },
    {
        "expression": 'country IN ["India", "USA", "UK"]',
        "context": {"country": "India"},
    },
    {
        "expression": 'country IN ["India", "USA", "UK"]',
        "context": {"country": "France"},
    },
    {
        "expression": 'name CONTAINS "John"',
        "context": {"name": "John Doe"},
    },
    {
        "expression": 'email STARTS_WITH "admin"',
        "context": {"email": "admin@example.com"},
    },
    {
        "expression": 'user.address.country == "India"',
        "context": {"user": {"address": {"country": "India"}}},
    },
    {
        "expression": '(age >= 18 AND verified == true) OR account_type == "premium"',
        "context": {"age": 15, "verified": False, "account_type": "premium"},
    },
    {
        "expression": "value == null",
        "context": {"value": None},
    },
]

for ex in examples:
    result = evaluate(ex["expression"], ex["context"])
    status = "=> TRUE" if result else "=> FALSE"
    print(f"\n{'-'*60}")
    print(f"Expression: {ex['expression']}")
    print(f"Context:    {ex['context']}")
    print(f"Result:     {status}")
