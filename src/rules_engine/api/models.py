from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# --- One-shot Evaluation ---

class EvaluateRequest(BaseModel):
    """Request model for one-shot expression evaluation."""

    expression: str = Field(
        ...,
        json_schema_extra={"example": 'age >= 18 AND country == "India"'},
        description="Rule expression string to evaluate.",
    )
    context: dict[str, Any] = Field(
        ...,
        json_schema_extra={"example": {"age": 25, "country": "India"}},
        description="Structured data context for variable resolution.",
    )


class EvaluateResponse(BaseModel):
    """Response model for expression evaluation."""

    matched: bool = Field(..., description="Evaluation result (True/False).")
    execution_time_ms: float = Field(0.0, description="Evaluation duration in milliseconds.")


# --- Validation ---

class ValidateRequest(BaseModel):
    """Request model for static rule/expression validation."""

    expression: str = Field(..., json_schema_extra={"example": 'age >= 18 AND country == "India"'})


class ValidateResponse(BaseModel):
    """Response model for expression validation."""

    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    variables: list[str] = Field(default_factory=list)


# --- Explanation ---

class ExplainRequest(BaseModel):
    """Request model for explanation trace mode."""

    expression: str = Field(..., json_schema_extra={"example": 'age >= 18 AND country == "India"'})
    context: dict[str, Any] = Field(..., json_schema_extra={"example": {"age": 20, "country": "USA"}})


class ExplainResponse(BaseModel):
    """Response model for explanation trace mode."""

    matched: bool
    ascii_trace: str
    tree: dict[str, Any]


# --- Rule Management ---

class RuleCreateRequest(BaseModel):
    """Request model for creating/updating a rule."""

    id: str = Field(..., json_schema_extra={"example": "premium_customer"})
    expression: str = Field(..., json_schema_extra={"example": 'age >= 18 AND account_type == "premium"'})
    description: str = Field("", json_schema_extra={"example": "Determine whether user is premium"})
    priority: int = Field(0, json_schema_extra={"example": 10})
    depends_on: list[str] = Field(default_factory=list, json_schema_extra={"example": []})


class RuleResponse(BaseModel):
    """Response model representing a stored rule definition."""

    id: str
    expression: str
    description: str
    priority: int
    depends_on: list[str]


# --- Batch Ruleset Evaluation ---

class EvaluateRulesetRequest(BaseModel):
    """Request model for evaluating all stored rules in SQLite against data context."""

    context: dict[str, Any] = Field(..., json_schema_extra={"example": {"age": 25, "country": "India"}})
    stop_on_first_match: bool = Field(False)
    enable_chaining: bool = Field(True)


class RuleSetResponse(BaseModel):
    """Response model for batch ruleset evaluation."""

    total_rules: int
    matched_count: int
    execution_time_ms: float
    matched_rules: list[dict[str, Any]]
    all_results: list[dict[str, Any]]


# --- Lexer Tokenization ---

class TokenizeRequest(BaseModel):
    """Request model for lexer tokenization."""

    expression: str = Field(..., json_schema_extra={"example": 'age >= 18 AND country == "India"'})


class TokenizeResponse(BaseModel):
    """Response model listing all tokens produced by the Lexer."""

    tokens: list[dict[str, Any]] = Field(default_factory=list)
    count: int = Field(0, description="Total number of tokens (excluding EOF).")
