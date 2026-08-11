"""Quick demo: Exercising the Click CLI commands programmatically."""

from click.testing import CliRunner

from rules_engine.cli import main

runner = CliRunner()

print(f"\n{'='*65}")
print("1. CLI Command: rules-engine evaluate")
print(f"{'='*65}")
res = runner.invoke(
    main,
    ["evaluate", 'age >= 18 AND country == "India"', "--data", '{"age": 25, "country": "India"}'],
)
print(res.output)

print(f"{'='*65}")
print("2. CLI Command: rules-engine validate")
print(f"{'='*65}")
res = runner.invoke(
    main,
    ["validate", 'user.age >= 18 AND user.country IN ["India", "USA"]'],
)
print(res.output)

print(f"{'='*65}")
print("3. CLI Command: rules-engine explain")
print(f"{'='*65}")
res = runner.invoke(
    main,
    ["explain", 'age >= 18 AND country == "India"', "--data", '{"age": 20, "country": "USA"}'],
)
print(res.output)
