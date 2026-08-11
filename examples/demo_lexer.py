"""Quick demo: see the lexer tokenize expressions."""

from rules_engine.lexer import Lexer

expressions = [
    'age >= 18 AND country == "India"',
    'age < 18 OR NOT verified',
    'country IN ["India", "USA", "UK"]',
    'name CONTAINS "John"',
    '(age >= 18 AND verified == true) OR account_type == "premium"',
    'user.address.country == "India"',
]

for expr in expressions:
    print(f"\n{'='*60}")
    print(f"Expression: {expr}")
    print(f"{'='*60}")
    tokens = Lexer(expr).tokenize()
    for token in tokens:
        print(f"  {token}")
