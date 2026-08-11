
from __future__ import annotations

from rules_engine.ast.nodes import (
    ASTNode,
    ComparisonNode,
    GroupNode,
    LiteralNode,
    LogicalNode,
    MembershipNode,
    NotNode,
    StringOpNode,
    VariableNode,
)
from rules_engine.exceptions import ParserError
from rules_engine.lexer.token import Token
from rules_engine.lexer.token_types import TokenType

# Token types that start a comparison operator.
_COMPARISON_OPS: frozenset[TokenType] = frozenset({
    TokenType.EQ,
    TokenType.NEQ,
    TokenType.GT,
    TokenType.LT,
    TokenType.GTE,
    TokenType.LTE,
})

# Token types for string operations.
_STRING_OPS: frozenset[TokenType] = frozenset({
    TokenType.CONTAINS,
    TokenType.STARTS_WITH,
    TokenType.ENDS_WITH,
})

# Token types that can start a primary expression.
_PRIMARY_TOKENS: frozenset[TokenType] = frozenset({
    TokenType.INTEGER,
    TokenType.FLOAT,
    TokenType.STRING,
    TokenType.TRUE,
    TokenType.FALSE,
    TokenType.NULL,
    TokenType.IDENTIFIER,
    TokenType.LPAREN,
})


class Parser:
    """Recursive-descent parser for the rules-engine expression language.

    Usage::

        from rules_engine.lexer import Lexer
        from rules_engine.parser import Parser

        tokens = Lexer('age >= 18 AND country == "India"').tokenize()
        ast = Parser(tokens).parse()

    Args:
        tokens: The token list produced by :class:`~rules_engine.lexer.Lexer`.

    Raises:
        ParserError: On any syntax error (unexpected token, missing operand,
            missing closing parenthesis, etc.).
    """

    def __init__(self, tokens: list[Token]) -> None:
        self._tokens = tokens
        self._pos: int = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def parse(self) -> ASTNode:
        """Parse the token list and return the root AST node.

        Raises:
            ParserError: If the expression is empty, malformed, or contains
                unexpected trailing tokens.
        """
        if self._is_at_end():
            self._error("Empty expression")

        ast = self._expression()

        # Ensure all tokens were consumed (except EOF).
        if not self._is_at_end():
            token = self._peek()
            self._error(f"Unexpected token after expression: {token.value!r}")

        return ast

    # ------------------------------------------------------------------
    # Grammar rules (lowest → highest precedence)
    # ------------------------------------------------------------------

    def _expression(self) -> ASTNode:
        """expression → or_expr"""
        return self._or_expr()

    def _or_expr(self) -> ASTNode:
        """or_expr → and_expr ( "OR" and_expr )*

        Left-associative: ``a OR b OR c`` → ``LogicalNode(LogicalNode(a, OR, b), OR, c)``
        """
        left = self._and_expr()

        while self._match(TokenType.OR):
            right = self._and_expr()
            left = LogicalNode(operator="OR", left=left, right=right)

        return left

    def _and_expr(self) -> ASTNode:
        """and_expr → not_expr ( "AND" not_expr )*

        Left-associative: ``a AND b AND c`` → ``LogicalNode(LogicalNode(a, AND, b), AND, c)``
        """
        left = self._not_expr()

        while self._match(TokenType.AND):
            right = self._not_expr()
            left = LogicalNode(operator="AND", left=left, right=right)

        return left

    def _not_expr(self) -> ASTNode:
        """not_expr → "NOT" not_expr | comparison

        Right-associative (unary): ``NOT NOT a`` → ``NotNode(NotNode(a))``
        """
        if self._match(TokenType.NOT):
            operand = self._not_expr()
            return NotNode(operand=operand)

        return self._comparison()

    def _comparison(self) -> ASTNode:
        """comparison → primary ( comp_op primary )?
                      | primary "IN" list_literal
                      | primary string_op primary

        Non-associative: only one operator is allowed.
        """
        left = self._primary()

        # Check for comparison operator.
        if self._peek().type in _COMPARISON_OPS:
            op_token = self._advance()
            right = self._primary()
            return ComparisonNode(left=left, operator=op_token.value, right=right)

        # Check for IN (membership).
        if self._match(TokenType.IN):
            values = self._list_literal()
            return MembershipNode(target=left, values=tuple(values))

        # Check for string operation.
        if self._peek().type in _STRING_OPS:
            op_token = self._advance()
            right = self._primary()
            return StringOpNode(left=left, operator=op_token.value, right=right)

        # No operator — just a primary on its own (e.g., a bare variable
        # like ``verified``, or a literal like ``true``).
        return left

    def _list_literal(self) -> list[ASTNode]:
        """list_literal → "[" ( primary ( "," primary )* )? "]"

        Returns the list of element nodes.
        """
        self._expect(TokenType.LBRACKET)

        elements: list[ASTNode] = []

        # Handle empty list.
        if self._peek().type == TokenType.RBRACKET:
            self._advance()
            return elements

        # First element.
        elements.append(self._primary())

        # Subsequent elements.
        while self._match(TokenType.COMMA):
            elements.append(self._primary())

        self._expect(TokenType.RBRACKET)
        return elements

    def _primary(self) -> ASTNode:
        """primary → INTEGER | FLOAT | STRING | TRUE | FALSE | NULL
                   | IDENTIFIER
                   | "(" expression ")"
        """
        token = self._peek()

        # Literals.
        if token.type in (
            TokenType.INTEGER,
            TokenType.FLOAT,
            TokenType.STRING,
            TokenType.TRUE,
            TokenType.FALSE,
            TokenType.NULL,
        ):
            self._advance()
            return LiteralNode(value=token.value)

        # Variable identifier.
        if token.type == TokenType.IDENTIFIER:
            self._advance()
            return VariableNode(name=token.value)

        # Parenthesized group.
        if token.type == TokenType.LPAREN:
            self._advance()
            expr = self._expression()
            self._expect(TokenType.RPAREN)
            return GroupNode(expression=expr)

        # Nothing matched — syntax error.
        self._error(f"Expected expression, got {token.value!r}")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _peek(self) -> Token:
        """Return the current token without consuming it."""
        return self._tokens[self._pos]

    def _advance(self) -> Token:
        """Consume and return the current token."""
        token = self._tokens[self._pos]
        self._pos += 1
        return token

    def _match(self, token_type: TokenType) -> Token | None:
        """If the current token matches *token_type*, consume and return it.

        Returns ``None`` if the token doesn't match (does not consume).
        """
        if self._peek().type == token_type:
            return self._advance()
        return None

    def _expect(self, token_type: TokenType) -> Token:
        """Consume the current token if it matches *token_type*.

        Raises:
            ParserError: If the current token doesn't match.
        """
        token = self._peek()
        if token.type != token_type:
            expected = token_type.name
            got = token.value if token.value is not None else token.type.name
            self._error(f"Expected {expected}, got {got!r}")
        return self._advance()

    def _is_at_end(self) -> bool:
        """Return ``True`` if the current token is ``EOF``."""
        return self._peek().type == TokenType.EOF

    def _error(self, message: str) -> Never:  # type: ignore[name-defined]
        """Raise a :class:`ParserError` with the current token's position."""
        token = self._peek()
        raise ParserError(message, line=token.line, column=token.column)
