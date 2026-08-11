# ⚡ Dynamic Rules Engine

> A standalone, zero-dependency Python library for parsing, validating, explaining, and executing human-readable business rule expressions — with a full REST API and interactive web dashboard.


## What Is This?

The **Dynamic Rules Engine** is a self-contained expression-language runtime built entirely from scratch in Python — no external parsing or evaluation libraries. It lets you write human-readable rules like:

```
age >= 18 AND country IN ["India", "USA"] AND account_type == "premium"
```

…and evaluate them against arbitrary structured data at runtime. Rules are decoupled from code, making them easy to change without deployments.

---

## Architecture

```
Expression String
       │
       ▼
┌──────────────┐      Converts characters into a typed
│    Lexer     │  ──▶  token stream (INTEGER, STRING,
└──────────────┘       IDENTIFIER, AND, OR, >=, …)
       │
       ▼
┌──────────────┐      Recursive-descent parser builds
│    Parser    │  ──▶  a typed Abstract Syntax Tree (AST)
└──────────────┘       with correct operator precedence
       │
       ▼
┌──────────────┐      Walks the AST, resolves variables
│  Evaluator   │  ──▶  from context, applies operators,
└──────────────┘       returns True / False
       │
       ▼
    Result (bool) + Execution Time (µs)
```

### Additional Modules

| Module                | Purpose                                                                  |
|-----------------------|--------------------------------------------------------------------------|
| `Explainer`           | Walks the AST alongside evaluation, capturing each step into a trace tree |
| `RuleValidator`       | Static analysis — validates syntax and extracts variable names without a data context |
| `RuleEngine`          | Orchestrates batch evaluation of `RuleSet`s with priority ordering and dependency chaining |
| `SQLiteRuleRepository`| Persists rule definitions to SQLite with full CRUD |
| `FastAPI App`         | Thin HTTP layer exposing all engine features as REST endpoints |
| `Web Dashboard`       | Interactive 6-tab browser playground |
| `CLI`                 | `rules-engine` command-line interface |

---

## Project Structure

```
src/rules_engine/
├── __init__.py          # Public API: evaluate(), explain(), validate()
├── lexer/               # Tokenizer — expression string → Token stream
├── parser/              # Recursive-descent parser — tokens → AST
├── ast/                 # AST node types and visitor pattern
├── evaluator/           # AST evaluator
├── operators/           # Comparison, logical, membership, string operators
├── context/             # EvaluationContext — variable resolution with dot-path support
├── explanation/         # Step-by-step AST trace engine
├── validation/          # Static expression validator
├── rules/               # Rule, RuleSet, RuleEngine, RuleResult
├── storage/             # Repository pattern + SQLiteRuleRepository
├── api/                 # FastAPI application + Pydantic models
│   └── static/          # Web dashboard (index.html)
├── cli.py               # Click CLI
└── exceptions/          # Custom exception hierarchy
```

---

## Quick Start

### Install

```bash
# Core library (zero dependencies)
pip install -e .

# With REST API and CLI
pip install -e ".[api,cli]"

# Everything including dev tools
pip install -e ".[all]"
```

## REST API

Start the server:

```bash
python -m uvicorn rules_engine.api.app:app --reload
```

### Endpoints

| Method      | Endpoint                    | Description |
|-------------|-----------------------|-------------|
| `GET`       | `/`                         | API info |
| `GET`       | `/dashboard`                | Interactive web dashboard |
| `GET`       | `/docs`                     | Swagger UI |
| `POST`      | `/evaluate`                 | Evaluate expression against context |
| `POST`      | `/explain`                  | Get step-by-step trace tree |
| `POST`      | `/validate`                 | Static syntax validation + variable extraction |
| `POST`      | `/tokenize`                 | Run lexer, return token stream |
| `POST`      | `/rules`                    | Create/update rule in SQLite |
| `GET`       | `/rules`                    | List all stored rules |
| `GET`       | `/rules/{id}`               | Get rule by ID |
| `DELETE`    | `/rules/{id}`               | Delete rule |
| `POST`      | `/rules/evaluate-set`       | Batch evaluate all stored rules |
| `POST`      | `/rules/{id}/evaluate`      | Evaluate a single stored rule |

### Example API Calls

```bash
# Evaluate
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{"expression": "age >= 18", "context": {"age": 25}}'
# {"matched": true, "execution_time_ms": 0.042}

# Tokenize
curl -X POST http://localhost:8000/tokenize \
  -d '{"expression": "age >= 18 AND country == \"India\""}' \
  -H "Content-Type: application/json"
# {"tokens": [{"type": "IDENTIFIER", "value": "age", "line": 1, "column": 1}, ...], "count": 7}

# Validate (no context needed)
curl -X POST http://localhost:8000/validate \
  -d '{"expression": "user.age >= 18 AND user.country == \"India\""}' \
  -H "Content-Type: application/json"
# {"is_valid": true, "errors": [], "warnings": [], "variables": ["user.age", "user.country"]}
```

---

## Web Dashboard

Open **http://localhost:8000/dashboard** for the interactive playground.

### Tabs

| Tab | What it does |
|---|---|
| ⚡ **Live Evaluator** | Type an expression + JSON context, see `MATCHED` or `FAILED` instantly with microsecond timing |
| 🌳 **Explain Mode** | Generates a visual step-by-step AST trace tree showing every sub-expression and short-circuit |
| 🔍 **Syntax & Variables** | Static validation — extracts variable names, shows errors, no context needed |
| 🔠 **Token Visualizer** | Shows the full lexer token stream with colour-coded token types (IDENTIFIER, INTEGER, AND, …) |
| 🗄 **SQLite Rules** | Create, list, delete named rules in SQLite; run batch evaluation against all stored rules |
| 📜 **History** | Logs every evaluation with timestamps, execution times, and session stats (avg/min/max ms) |

**Tip:** Press `Ctrl+Enter` anywhere to run the active tab.

---

## CLI

```bash
# Evaluate
rules-engine evaluate --expression 'age >= 18' --context '{"age": 25}'

# Explain
rules-engine explain --expression 'age >= 18 AND country == "India"' --context '{"age": 20, "country": "India"}'

# Validate
rules-engine validate --expression 'user.age >= 18'

# Rule management
rules-engine rules list
rules-engine rules add --id is_adult --expression "age >= 18" --priority 10
rules-engine rules delete --id is_adult
```


## Design Decisions

**Why a custom Lexer/Parser?** Building the Lexer and recursive-descent Parser from scratch demonstrates full understanding of how expression languages work — tokenisation, grammar, operator precedence, and AST construction. Using a library (like `lark` or `pyparsing`) would hide all of that.

**Why the Visitor pattern?** The AST uses the Visitor pattern, which allows multiple independent operations (evaluate, explain, validate) to walk the same AST without modifying the node classes. The Evaluator and Explainer are both ASTVisitors.

**Why SQLite?** SQLite requires zero infrastructure and is part of Python's standard library. The Repository pattern (`RuleRepository` abstract base) means you could swap it for PostgreSQL or any other store without touching the engine code.

**Why FastAPI?** FastAPI provides automatic Swagger/ReDoc documentation, type-safe request/response validation via Pydantic, and excellent performance. The app is an optional extra on top of the core library — the library itself has zero dependencies.

---

## License

MIT — see [LICENSE](LICENSE).
