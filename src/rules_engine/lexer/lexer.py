
from __future__ import annotations

from rules_engine.exceptions import LexerError
from rules_engine.lexer.token import Token
from rules_engine.lexer.token_types import TokenType

# Keyword lookup table — maps uppercased keyword text to its TokenType.
# Used by _read_identifier_or_keyword to distinguish keywords from identifiers.
_KEYWORDS: dict[str, TokenType] = {
    "AND": TokenType.AND,
    "OR": TokenType.OR,
    "NOT": TokenType.NOT,
    "IN": TokenType.IN,
    "TRUE": TokenType.TRUE,
    "FALSE": TokenType.FALSE,
    "NULL": TokenType.NULL,
    "CONTAINS": TokenType.CONTAINS,
    "STARTS_WITH": TokenType.STARTS_WITH,
    "ENDS_WITH": TokenType.ENDS_WITH,
}

# Escape sequences recognized inside double-quoted strings.
_ESCAPE_CHARS: dict[str, str] = {
    '"': '"',
    "\\": "\\",
    "n": "\n",
    "t": "\t",
}


class Lexer:
    """Tokenizer for the rules-engine expression language.

    Usage::

        lexer = Lexer('age >= 18 AND country == "India"')
        tokens = lexer.tokenize()

    The returned list is always terminated by a ``TokenType.EOF`` token.

    Args:
        source: The expression string to tokenize.

    Raises:
        LexerError: On any lexical error (unexpected character, unterminated
            string, invalid escape sequence, etc.).
    """

    def __init__(self, source: str) -> None:
        self._source = source
        self._pos: int = 0          # current index into _source
        self._line: int = 1         # 1-based current line
        self._col: int = 1          # 1-based current column
        self._start_line: int = 1   # line at the start of the current token
        self._start_col: int = 1    # column at the start of the current token

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def tokenize(self) -> list[Token]:
        """Scan the source and return the complete list of tokens.

        Returns:
            A list of :class:`Token` objects, always ending with
            ``TokenType.EOF``.

        Raises:
            LexerError: If the source contains invalid lexical elements.
        """
        tokens: list[Token] = []

        while not self._is_at_end():
            self._skip_whitespace()
            if self._is_at_end():
                break

            # Record where this token starts (for position tracking).
            self._start_line = self._line
            self._start_col = self._col

            token = self._scan_token()
            tokens.append(token)

        tokens.append(Token(TokenType.EOF, None, self._line, self._col))
        return tokens

    # ------------------------------------------------------------------
    # Scanner dispatch
    # ------------------------------------------------------------------

    def _scan_token(self) -> Token:
        """Identify and return the next token starting at the current position."""
        ch = self._peek()

        # --- Single-character tokens ---
        if ch == "(":
            self._advance()
            return self._make_token(TokenType.LPAREN, "(")
        if ch == ")":
            self._advance()
            return self._make_token(TokenType.RPAREN, ")")
        if ch == "[":
            self._advance()
            return self._make_token(TokenType.LBRACKET, "[")
        if ch == "]":
            self._advance()
            return self._make_token(TokenType.RBRACKET, "]")
        if ch == ",":
            self._advance()
            return self._make_token(TokenType.COMMA, ",")

        # --- Two-character operators (must check before single-char) ---
        if ch == "=" and self._peek_next() == "=":
            self._advance()
            self._advance()
            return self._make_token(TokenType.EQ, "==")
        if ch == "!" and self._peek_next() == "=":
            self._advance()
            self._advance()
            return self._make_token(TokenType.NEQ, "!=")
        if ch == ">" and self._peek_next() == "=":
            self._advance()
            self._advance()
            return self._make_token(TokenType.GTE, ">=")
        if ch == "<" and self._peek_next() == "=":
            self._advance()
            self._advance()
            return self._make_token(TokenType.LTE, "<=")

        # --- Single-character operators ---
        if ch == ">":
            self._advance()
            return self._make_token(TokenType.GT, ">")
        if ch == "<":
            self._advance()
            return self._make_token(TokenType.LT, "<")

        # --- String literal ---
        if ch == '"':
            return self._read_string()

        # --- Numeric literal ---
        if ch.isdigit():
            return self._read_number()

        # --- Identifier or keyword ---
        if ch.isalpha() or ch == "_":
            return self._read_identifier_or_keyword()

        # --- Unrecognized character ---
        self._error(f"Unexpected character: {ch!r}")

    # ------------------------------------------------------------------
    # Token readers
    # ------------------------------------------------------------------

    def _read_number(self) -> Token:
        """Read an integer or floating-point number.

        Supports sequences like ``42``, ``3.14``. Does NOT consume a leading
        sign (``-`` / ``+``); the parser handles unary operators.
        """
        start = self._pos
        has_dot = False

        while not self._is_at_end() and (self._peek().isdigit() or self._peek() == "."):
            if self._peek() == ".":
                if has_dot:
                    self._error("Invalid number: multiple decimal points")
                # Make sure the dot is followed by a digit — otherwise it's
                # the end of the number (e.g., ``42.`` is invalid).
                next_ch = self._peek_next()
                if next_ch is None or not next_ch.isdigit():
                    self._error("Invalid number: trailing decimal point")
                has_dot = True
            self._advance()

        text = self._source[start : self._pos]

        if has_dot:
            return self._make_token(TokenType.FLOAT, float(text))
        return self._make_token(TokenType.INTEGER, int(text))

    def _read_string(self) -> Token:
        """Read a double-quoted string literal with escape-sequence support.

        Supported escape sequences: ``\\"``, ``\\\\``, ``\\n``, ``\\t``.

        Raises:
            LexerError: On unterminated strings or invalid escape sequences.
        """
        self._advance()  # consume opening quote

        chars: list[str] = []

        while not self._is_at_end():
            ch = self._peek()

            if ch == '"':
                self._advance()  # consume closing quote
                return self._make_token(TokenType.STRING, "".join(chars))

            if ch == "\\":
                self._advance()  # consume backslash
                if self._is_at_end():
                    self._error("Unterminated string: unexpected end of input after backslash")
                escape_ch = self._peek()
                if escape_ch not in _ESCAPE_CHARS:
                    self._error(f"Invalid escape sequence: \\{escape_ch}")
                chars.append(_ESCAPE_CHARS[escape_ch])
                self._advance()
                continue

            if ch == "\n":
                self._error("Unterminated string: unexpected newline")

            chars.append(ch)
            self._advance()

        self._error("Unterminated string: unexpected end of input")

    def _read_identifier_or_keyword(self) -> Token:
        """Read an identifier or keyword.

        Identifiers match ``[a-zA-Z_][a-zA-Z0-9_.]*``. The trailing portion
        allows dotted paths like ``user.address.country``.

        After reading, the text is checked against the keyword table
        (case-insensitive). If it matches a keyword, the corresponding
        ``TokenType`` is returned. Otherwise it is an ``IDENTIFIER``.
        """
        start = self._pos

        # First character: letter or underscore (already verified by caller).
        self._advance()

        # Subsequent characters: letter, digit, underscore, or dot.
        while not self._is_at_end() and (
            self._peek().isalnum() or self._peek() in ("_", ".")
        ):
            # Don't let an identifier end with a dot — that's likely a typo
            # or the start of a method call (which we don't support).
            if self._peek() == ".":
                # Peek ahead: if the next char after the dot isn't a valid
                # identifier-continuation char, stop here.
                next_ch = self._peek_next()
                if next_ch is None or not (next_ch.isalpha() or next_ch == "_"):
                    break
            self._advance()

        text = self._source[start : self._pos]

        # Check keyword table (case-insensitive).
        token_type = _KEYWORDS.get(text.upper())
        if token_type is not None:
            # For boolean/null keywords, return the Python value.
            if token_type == TokenType.TRUE:
                return self._make_token(token_type, True)
            if token_type == TokenType.FALSE:
                return self._make_token(token_type, False)
            if token_type == TokenType.NULL:
                return self._make_token(token_type, None)
            return self._make_token(token_type, text.upper())

        return self._make_token(TokenType.IDENTIFIER, text)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _peek(self) -> str:
        """Return the current character without consuming it.

        Raises:
            LexerError: If called when already at end of source.
        """
        if self._is_at_end():
            self._error("Unexpected end of input")
        return self._source[self._pos]

    def _peek_next(self) -> str | None:
        """Return the character after the current one, or ``None`` if at/near end."""
        next_pos = self._pos + 1
        if next_pos >= len(self._source):
            return None
        return self._source[next_pos]

    def _advance(self) -> str:
        """Consume the current character and advance position tracking.

        Returns:
            The consumed character.
        """
        ch = self._source[self._pos]
        self._pos += 1

        if ch == "\n":
            self._line += 1
            self._col = 1
        else:
            self._col += 1

        return ch

    def _skip_whitespace(self) -> None:
        """Advance past any whitespace characters at the current position."""
        while not self._is_at_end() and self._source[self._pos] in (" ", "\t", "\r", "\n"):
            self._advance()

    def _is_at_end(self) -> bool:
        """Return ``True`` if the scanner has consumed all source characters."""
        return self._pos >= len(self._source)

    def _make_token(self, token_type: TokenType, value: object) -> Token:
        """Create a :class:`Token` stamped with the position where the current token started."""
        return Token(type=token_type, value=value, line=self._start_line, column=self._start_col)

    def _error(self, message: str) -> Never:  # type: ignore[name-defined]
        """Raise a :class:`LexerError` with current position context.

        Uses ``_start_line`` / ``_start_col`` if they've been set for the
        current token, otherwise falls back to ``_line`` / ``_col``.
        """
        raise LexerError(message, line=self._start_line, column=self._start_col)
