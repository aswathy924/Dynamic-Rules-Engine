"""Quick demo: Batch RuleSet evaluation and Rule Chaining."""

from rules_engine import Rule, RuleEngine, RuleSet

# Define a RuleSet for User Qualification
ruleset = RuleSet([
    Rule(
        id="is_adult",
        expression="age >= 18",
        description="User must be an adult",
        priority=100,
    ),
    Rule(
        id="india_resident",
        expression='country == "India"',
        description="User must reside in India",
        priority=90,
    ),
    Rule(
        id="premium_tier",
        expression='account_type == "premium"',
        description="User has premium subscription",
        priority=80,
    ),
    Rule(
        id="vip_lounge_access",
        expression="vip_member == true",
        description="VIP Lounge Access granted",
        priority=50,
        depends_on=["is_adult", "premium_tier"],  # Rule Chaining
    ),
])

engine = RuleEngine()

user_contexts = [
    {
        "name": "Alice (Qualified VIP)",
        "data": {
            "age": 25,
            "country": "India",
            "account_type": "premium",
            "vip_member": True,
        },
    },
    {
        "name": "Bob (Underage VIP attempt)",
        "data": {
            "age": 16,
            "country": "India",
            "account_type": "premium",
            "vip_member": True,
        },
    },
]

for user in user_contexts:
    print(f"\n{'='*65}")
    print(f"Evaluating Ruleset for: {user['name']}")
    print(f"{'='*65}")

    result = engine.evaluate_ruleset(ruleset, user["data"])
    print(f"Matched Rules: {result.matched_count} / {result.total_rules}")
    print(f"Execution Time: {result.execution_time_ms:.2f} ms\n")

    for res in result.all_results:
        status = "=> MATCHED" if res.matched else "=> SKIPPED / FAILED"
        reason = f" ({res.details.get('skipped_reason')})" if "skipped_reason" in res.details else ""
        print(f"  Rule '{res.rule_id}': {status}{reason}")
