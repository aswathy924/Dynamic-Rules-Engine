"""Quick demo: SQLite Persistence & Repository Pattern."""

from pathlib import Path
import tempfile

from rules_engine import Rule, RuleEngine, SQLiteRuleRepository

with tempfile.TemporaryDirectory() as temp_dir:
    db_path = Path(temp_dir) / "demo_rules.db"
    print(f"Creating SQLite Database at: {db_path}\n")

    # 1. Store Rules in SQLite
    repo = SQLiteRuleRepository(str(db_path))
    repo.save(Rule(id="is_adult", expression="age >= 18", priority=10))
    repo.save(Rule(id="india_user", expression='country == "India"', priority=20))

    print("Saved 2 rules into SQLite database.")

    # 2. Reload RuleSet from DB in a new repository connection
    repo2 = SQLiteRuleRepository(str(db_path))
    ruleset = repo2.to_ruleset()
    print(f"Reloaded RuleSet with {len(ruleset)} rules from DB.")

    # 3. Evaluate loaded ruleset against user context
    engine = RuleEngine()
    context = {"age": 22, "country": "India"}
    result = engine.evaluate_ruleset(ruleset, context)

    print("\nEvaluation Results for Context:", context)
    for res in result.all_results:
        print(f"  Rule '{res.rule_id}': {'MATCHED' if res.matched else 'FAILED'}")

    repo.close()
    repo2.close()
