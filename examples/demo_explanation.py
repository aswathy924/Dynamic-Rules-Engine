"""Quick demo: Explanation Mode & Visual ASCII Trace Trees."""

from rules_engine import explain, validate

expression = 'age >= 18 AND (country == "India" OR account_type == "premium")'
context = {
    "age": 20,
    "country": "USA",
    "account_type": "premium",
}

print(f"\n{'='*70}")
print("1. Static Rule Validation & Variable Extraction")
print(f"{'='*70}")
val_res = validate(expression)
print(f"Expression Valid: {val_res.is_valid}")
print(f"Extracted Variables: {sorted(val_res.variables)}")

print(f"\n{'='*70}")
print("2. Explanation Mode - Step-by-Step AST Trace")
print(f"{'='*70}")
print(f"Expression: {expression}")
print(f"Context:    {context}\n")

tree = explain(expression, context)
print(tree.format_ascii())
