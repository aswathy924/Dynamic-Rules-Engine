from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import HTMLResponse, JSONResponse

from rules_engine.api.models import (
    EvaluateRequest,
    EvaluateResponse,
    EvaluateRulesetRequest,
    ExplainRequest,
    ExplainResponse,
    RuleCreateRequest,
    RuleResponse,
    RuleSetResponse,
    TokenizeRequest,
    TokenizeResponse,
    ValidateRequest,
    ValidateResponse,
)
from rules_engine.exceptions import (
    EvaluationError,
    LexerError,
    ParserError,
    RulesEngineError,
    ValidationError,
)
from rules_engine.explanation.explainer import Explainer
from rules_engine.rules.engine import RuleEngine
from rules_engine.rules.rule import Rule
from rules_engine.storage.repository import RuleRepository
from rules_engine.storage.sqlite_repository import SQLiteRuleRepository
from rules_engine.validation.validator import RuleValidator


def create_app(repository: RuleRepository | None = None) -> FastAPI:
    """Application factory creating a FastAPI app with injected storage.

    Args:
        repository: Injected :class:`~rules_engine.storage.repository.RuleRepository`.
            Defaults to an in-memory :class:`~rules_engine.storage.sqlite_repository.SQLiteRuleRepository`.
    """
    app = FastAPI(
        title="Dynamic Rules Engine API",
        description="REST API for parsing, validating, explaining, and executing business rules.",
        version="0.1.0",
    )

    repo = repository or SQLiteRuleRepository(":memory:")
    engine = RuleEngine()
    validator = RuleValidator()

    # --- Exception Handlers ---

    @app.exception_handler(RulesEngineError)
    async def rules_engine_error_handler(request: Any, exc: RulesEngineError) -> JSONResponse:
        status_code = status.HTTP_400_BAD_REQUEST
        if isinstance(exc, ValidationError):
            status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
        elif isinstance(exc, (LexerError, ParserError, EvaluationError)):
            status_code = status.HTTP_400_BAD_REQUEST

        return JSONResponse(
            status_code=status_code,
            content={"detail": str(exc)},
        )

    # --- Dashboard & Root Endpoints ---

    @app.get("/", tags=["Root"])
    def root() -> dict[str, str]:
        """Root endpoint linking to interactive dashboard & docs."""
        return {
            "name": "Dynamic Rules Engine API",
            "version": "0.1.0",
            "dashboard": "/dashboard",
            "documentation": "/docs",
            "redoc": "/redoc",
        }

    @app.get("/dashboard", response_class=HTMLResponse, tags=["Dashboard"])
    def dashboard() -> HTMLResponse:
        """Serve the live interactive web dashboard and expression playground."""
        from pathlib import Path
        html_file = Path(__file__).parent / "static" / "index.html"
        if not html_file.is_file():
            raise HTTPException(status_code=404, detail="Dashboard UI file not found")
        return HTMLResponse(content=html_file.read_text(encoding="utf-8"))

    @app.post("/tokenize", response_model=TokenizeResponse, tags=["Lexer"])
    def tokenize_expression(payload: TokenizeRequest) -> TokenizeResponse:
        """Run the Lexer on an expression and return the full token stream (excluding EOF)."""
        from rules_engine.lexer import Lexer
        from rules_engine.lexer.token_types import TokenType
        tokens = Lexer(payload.expression).tokenize()
        token_list = [
            {
                "type": tok.type.name,
                "value": tok.value,
                "line": tok.line,
                "column": tok.column,
            }
            for tok in tokens
            if tok.type is not TokenType.EOF
        ]
        return TokenizeResponse(tokens=token_list, count=len(token_list))


    # --- Core Pipeline Endpoints ---

    @app.post("/evaluate", response_model=EvaluateResponse, tags=["Evaluation"])
    def evaluate_expression(payload: EvaluateRequest) -> EvaluateResponse:
        """Evaluate a raw expression string against a data context."""
        start = time.perf_counter()
        from rules_engine import evaluate
        result = evaluate(payload.expression, payload.context)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return EvaluateResponse(matched=result, execution_time_ms=round(elapsed_ms, 3))

    @app.post("/validate", response_model=ValidateResponse, tags=["Validation"])
    def validate_expression(payload: ValidateRequest) -> ValidateResponse:
        """Statically validate an expression string and extract referenced variables."""
        val_res = validator.validate_expression(payload.expression)
        return ValidateResponse(
            is_valid=val_res.is_valid,
            errors=val_res.errors,
            warnings=val_res.warnings,
            variables=sorted(val_res.variables),
        )

    @app.post("/explain", response_model=ExplainResponse, tags=["Explanation"])
    def explain_expression(payload: ExplainRequest) -> ExplainResponse:
        """Trace expression evaluation step-by-step and produce visual ASCII/JSON tree."""
        from rules_engine import explain
        tree = explain(payload.expression, payload.context)
        return ExplainResponse(
            matched=tree.final_result,
            ascii_trace=tree.format_ascii(use_unicode=False),
            tree=tree.to_dict(),
        )

    # --- Rule Management (CRUD) ---

    @app.post("/rules", response_model=RuleResponse, status_code=status.HTTP_201_CREATED, tags=["Rules"])
    def create_or_update_rule(payload: RuleCreateRequest) -> RuleResponse:
        """Create or update a rule definition in SQLite."""
        rule = Rule(
            id=payload.id,
            expression=payload.expression,
            description=payload.description,
            priority=payload.priority,
            depends_on=payload.depends_on,
        )
        saved = repo.save(rule)
        return RuleResponse(**saved.to_dict())

    @app.get("/rules", response_model=list[RuleResponse], tags=["Rules"])
    def list_rules() -> list[RuleResponse]:
        """List all stored rules sorted by priority descending."""
        rules = repo.list_all()
        return [RuleResponse(**r.to_dict()) for r in rules]

    # NOTE: /rules/evaluate-set MUST be declared before /rules/{rule_id}
    # to prevent FastAPI from matching "evaluate-set" as a rule_id path param.

    @app.post("/rules/evaluate-set", response_model=RuleSetResponse, tags=["Execution"])
    def evaluate_ruleset(payload: EvaluateRulesetRequest) -> RuleSetResponse:
        """Batch evaluate all stored rules in SQLite against data context."""
        ruleset = repo.to_ruleset()
        res = engine.evaluate_ruleset(
            ruleset,
            payload.context,
            stop_on_first_match=payload.stop_on_first_match,
            enable_chaining=payload.enable_chaining,
        )
        return RuleSetResponse(**res.to_dict())

    @app.get("/rules/{rule_id}", response_model=RuleResponse, tags=["Rules"])
    def get_rule(rule_id: str) -> RuleResponse:
        """Retrieve a specific rule by ID."""
        rule = repo.get(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule '{rule_id}' not found",
            )
        return RuleResponse(**rule.to_dict())

    @app.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Rules"])
    def delete_rule(rule_id: str) -> None:
        """Delete a rule by ID."""
        deleted = repo.delete(rule_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule '{rule_id}' not found",
            )

    @app.post("/rules/{rule_id}/evaluate", tags=["Execution"])
    def evaluate_single_rule(rule_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Evaluate a stored rule against context."""
        rule = repo.get(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rule '{rule_id}' not found",
            )
        result = engine.evaluate_rule(rule, payload)
        return result.to_dict()

    return app


# Default app instance for uvicorn
app = create_app()
