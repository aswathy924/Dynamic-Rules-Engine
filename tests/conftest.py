"""Shared pytest fixtures for the rules-engine test suite."""

from __future__ import annotations

import pytest

from rules_engine.ast import ASTNode
from rules_engine.lexer import Lexer, Token, TokenType
from rules_engine.parser import Parser


@pytest.fixture
def tokenize():
    """Return a helper that tokenizes a string and returns the token list.

    The returned list includes the trailing EOF token. Use ``tokenize("expr")``
    in tests for brevity.
    """

    def _tokenize(expression: str) -> list[Token]:
        return Lexer(expression).tokenize()

    return _tokenize


@pytest.fixture
def token_types():
    """Return a helper that tokenizes a string and returns just the token types.

    Includes the trailing ``EOF`` type. Useful when you only care about
    the *sequence* of token kinds, not their values.
    """

    def _types(expression: str) -> list[TokenType]:
        return [t.type for t in Lexer(expression).tokenize()]

    return _types


@pytest.fixture
def parse():
    """Return a helper that lexes + parses an expression string.

    Returns the root :class:`ASTNode`. Use ``parse("expr")`` in tests
    for brevity.
    """

    def _parse(expression: str) -> ASTNode:
        tokens = Lexer(expression).tokenize()
        return Parser(tokens).parse()

    return _parse


@pytest.fixture
def eval_expr():
    """Return a helper that evaluates an expression against a context dict.

    Usage: ``eval_expr('age >= 18', {"age": 25})`` → ``True``
    """
    from rules_engine import evaluate as _evaluate

    def _eval(expression: str, context: dict) -> bool:
        return _evaluate(expression, context)

    return _eval
