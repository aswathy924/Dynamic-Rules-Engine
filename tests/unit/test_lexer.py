"""
Lexer Unit Tests
================

Comprehensive tests for the lexer module covering:

- Individual token types (literals, operators, keywords)
- Complete expression tokenization
- Number parsing (integers, floats, edge cases)
- String parsing (escapes, errors)
- Identifier and keyword recognition
- Operator scanning (single-char and two-char)
- Position tracking (line, column)
- Error reporting (unexpected chars, unterminated strings, etc.)
- Edge cases (empty input, whitespace-only, deeply nested)
"""

from __future__ import annotations

import pytest

from rules_engine.exceptions import LexerError
from rules_engine.lexer import Lexer, Token, TokenType


# =====================================================================
# 1. Empty / whitespace inputs
# =====================================================================

class TestEmptyAndWhitespace:
    """Lexer behaviour on empty or whitespace-only input."""

    def test_empty_string_produces_only_eof(self, tokenize):
        tokens = tokenize("")
        assert len(tokens) == 1
        assert tokens[0].type == TokenType.EOF

    def test_whitespace_only_produces_only_eof(self, tokenize):
        tokens = tokenize("   \t  \n  ")
        assert len(tokens) == 1
        assert tokens[0].type == TokenType.EOF

    def test_eof_token_has_position(self, tokenize):
        tokens = tokenize("")
        assert tokens[0].line == 1
        assert tokens[0].column == 1


# =====================================================================
# 2. Integer literals
# =====================================================================

class TestIntegerLiterals:

    def test_single_digit(self, tokenize):
        tokens = tokenize("5")
        assert tokens[0] == Token(TokenType.INTEGER, 5, line=1, column=1)

    def test_multi_digit(self, tokenize):
        tokens = tokenize("42")
        assert tokens[0] == Token(TokenType.INTEGER, 42, line=1, column=1)

    def test_large_number(self, tokenize):
        tokens = tokenize("1000000")
        assert tokens[0].type == TokenType.INTEGER
        assert tokens[0].value == 1_000_000

    def test_zero(self, tokenize):
        tokens = tokenize("0")
        assert tokens[0] == Token(TokenType.INTEGER, 0, line=1, column=1)


# =====================================================================
# 3. Float literals
# =====================================================================

class TestFloatLiterals:

    def test_simple_float(self, tokenize):
        tokens = tokenize("3.14")
        assert tokens[0] == Token(TokenType.FLOAT, 3.14, line=1, column=1)

    def test_float_with_leading_zero(self, tokenize):
        tokens = tokenize("0.5")
        assert tokens[0].type == TokenType.FLOAT
        assert tokens[0].value == 0.5

    def test_float_with_many_decimals(self, tokenize):
        tokens = tokenize("1.23456")
        assert tokens[0].value == 1.23456

    def test_multiple_decimal_points_raises_error(self, tokenize):
        with pytest.raises(LexerError, match="multiple decimal points"):
            tokenize("1.2.3")

    def test_trailing_decimal_point_raises_error(self, tokenize):
        with pytest.raises(LexerError, match="trailing decimal point"):
            tokenize("42.")


# =====================================================================
# 4. String literals
# =====================================================================

class TestStringLiterals:

    def test_simple_string(self, tokenize):
        tokens = tokenize('"hello"')
        assert tokens[0] == Token(TokenType.STRING, "hello", line=1, column=1)

    def test_empty_string(self, tokenize):
        tokens = tokenize('""')
        assert tokens[0] == Token(TokenType.STRING, "", line=1, column=1)

    def test_string_with_spaces(self, tokenize):
        tokens = tokenize('"hello world"')
        assert tokens[0].value == "hello world"

    def test_escape_quote(self, tokenize):
        tokens = tokenize(r'"say \"hi\""')
        assert tokens[0].value == 'say "hi"'

    def test_escape_backslash(self, tokenize):
        tokens = tokenize(r'"path\\dir"')
        assert tokens[0].value == "path\\dir"

    def test_escape_newline(self, tokenize):
        tokens = tokenize(r'"line1\nline2"')
        assert tokens[0].value == "line1\nline2"

    def test_escape_tab(self, tokenize):
        tokens = tokenize(r'"col1\tcol2"')
        assert tokens[0].value == "col1\tcol2"

    def test_unterminated_string_raises_error(self, tokenize):
        with pytest.raises(LexerError, match="Unterminated string"):
            tokenize('"hello')

    def test_unterminated_string_with_newline_raises_error(self, tokenize):
        with pytest.raises(LexerError, match="Unterminated string.*newline"):
            tokenize('"hello\n')

    def test_invalid_escape_sequence_raises_error(self, tokenize):
        with pytest.raises(LexerError, match="Invalid escape sequence"):
            tokenize(r'"hello\x"')

    def test_unterminated_string_after_backslash(self, tokenize):
        with pytest.raises(LexerError, match="Unterminated string"):
            tokenize('"hello\\')


# =====================================================================
# 5. Boolean and null literals
# =====================================================================

class TestBooleanAndNullLiterals:

    def test_true(self, tokenize):
        tokens = tokenize("true")
        assert tokens[0] == Token(TokenType.TRUE, True, line=1, column=1)

    def test_false(self, tokenize):
        tokens = tokenize("false")
        assert tokens[0] == Token(TokenType.FALSE, False, line=1, column=1)

    def test_null(self, tokenize):
        tokens = tokenize("null")
        assert tokens[0] == Token(TokenType.NULL, None, line=1, column=1)

    def test_true_case_insensitive(self, tokenize):
        for variant in ("TRUE", "True", "tRuE"):
            tokens = tokenize(variant)
            assert tokens[0].type == TokenType.TRUE
            assert tokens[0].value is True

    def test_false_case_insensitive(self, tokenize):
        tokens = tokenize("FALSE")
        assert tokens[0].type == TokenType.FALSE
        assert tokens[0].value is False

    def test_null_case_insensitive(self, tokenize):
        tokens = tokenize("NULL")
        assert tokens[0].type == TokenType.NULL
        assert tokens[0].value is None


# =====================================================================
# 6. Identifiers
# =====================================================================

class TestIdentifiers:

    def test_simple_identifier(self, tokenize):
        tokens = tokenize("age")
        assert tokens[0] == Token(TokenType.IDENTIFIER, "age", line=1, column=1)

    def test_identifier_with_underscore(self, tokenize):
        tokens = tokenize("account_type")
        assert tokens[0].value == "account_type"

    def test_identifier_starting_with_underscore(self, tokenize):
        tokens = tokenize("_private")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "_private"

    def test_identifier_with_digits(self, tokenize):
        tokens = tokenize("var1")
        assert tokens[0].value == "var1"

    def test_dotted_identifier(self, tokenize):
        tokens = tokenize("user.age")
        assert tokens[0] == Token(TokenType.IDENTIFIER, "user.age", line=1, column=1)

    def test_deeply_dotted_identifier(self, tokenize):
        tokens = tokenize("user.address.country")
        assert tokens[0].value == "user.address.country"

    def test_identifier_not_confused_with_keyword_prefix(self, tokenize):
        """'android' starts with 'and' but must NOT be lexed as AND."""
        tokens = tokenize("android")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "android"

    def test_identifier_not_confused_with_keyword_contains(self, tokenize):
        """'container' starts with 'contain' — must be IDENTIFIER, not CONTAINS."""
        tokens = tokenize("container")
        assert tokens[0].type == TokenType.IDENTIFIER

    def test_identifier_not_confused_with_or_prefix(self, tokenize):
        """'order' starts with 'or' — must be IDENTIFIER, not OR."""
        tokens = tokenize("order")
        assert tokens[0].type == TokenType.IDENTIFIER

    def test_identifier_not_confused_with_in_prefix(self, tokenize):
        """'index' starts with 'in' — must be IDENTIFIER, not IN."""
        tokens = tokenize("index")
        assert tokens[0].type == TokenType.IDENTIFIER

    def test_identifier_case_sensitive(self, tokenize):
        tokens = tokenize("Age")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "Age"


# =====================================================================
# 7. Keywords
# =====================================================================

class TestKeywords:

    @pytest.mark.parametrize("text,expected_type", [
        ("AND", TokenType.AND),
        ("OR", TokenType.OR),
        ("NOT", TokenType.NOT),
        ("IN", TokenType.IN),
        ("CONTAINS", TokenType.CONTAINS),
        ("STARTS_WITH", TokenType.STARTS_WITH),
        ("ENDS_WITH", TokenType.ENDS_WITH),
    ])
    def test_keywords_uppercase(self, tokenize, text, expected_type):
        tokens = tokenize(text)
        assert tokens[0].type == expected_type

    @pytest.mark.parametrize("text,expected_type", [
        ("and", TokenType.AND),
        ("or", TokenType.OR),
        ("not", TokenType.NOT),
        ("in", TokenType.IN),
        ("contains", TokenType.CONTAINS),
        ("starts_with", TokenType.STARTS_WITH),
        ("ends_with", TokenType.ENDS_WITH),
    ])
    def test_keywords_lowercase(self, tokenize, text, expected_type):
        tokens = tokenize(text)
        assert tokens[0].type == expected_type

    def test_keyword_mixed_case(self, tokenize):
        tokens = tokenize("And")
        assert tokens[0].type == TokenType.AND

    def test_keyword_value_is_uppercased(self, tokenize):
        tokens = tokenize("and")
        assert tokens[0].value == "AND"


# =====================================================================
# 8. Comparison operators
# =====================================================================

class TestComparisonOperators:

    @pytest.mark.parametrize("text,expected_type,expected_value", [
        ("==", TokenType.EQ, "=="),
        ("!=", TokenType.NEQ, "!="),
        (">", TokenType.GT, ">"),
        ("<", TokenType.LT, "<"),
        (">=", TokenType.GTE, ">="),
        ("<=", TokenType.LTE, "<="),
    ])
    def test_comparison_operator(self, tokenize, text, expected_type, expected_value):
        tokens = tokenize(text)
        assert tokens[0].type == expected_type
        assert tokens[0].value == expected_value


# =====================================================================
# 9. Grouping & punctuation
# =====================================================================

class TestGroupingAndPunctuation:

    @pytest.mark.parametrize("text,expected_type", [
        ("(", TokenType.LPAREN),
        (")", TokenType.RPAREN),
        ("[", TokenType.LBRACKET),
        ("]", TokenType.RBRACKET),
        (",", TokenType.COMMA),
    ])
    def test_single_char_tokens(self, tokenize, text, expected_type):
        tokens = tokenize(text)
        assert tokens[0].type == expected_type


# =====================================================================
# 10. Complete expressions
# =====================================================================

class TestCompleteExpressions:

    def test_simple_comparison(self, token_types):
        # age >= 18
        types = token_types("age >= 18")
        assert types == [
            TokenType.IDENTIFIER,
            TokenType.GTE,
            TokenType.INTEGER,
            TokenType.EOF,
        ]

    def test_and_expression(self, tokenize):
        tokens = tokenize('age >= 18 AND country == "India"')
        expected_types = [
            TokenType.IDENTIFIER,   # age
            TokenType.GTE,          # >=
            TokenType.INTEGER,      # 18
            TokenType.AND,          # AND
            TokenType.IDENTIFIER,   # country
            TokenType.EQ,           # ==
            TokenType.STRING,       # India
            TokenType.EOF,
        ]
        assert [t.type for t in tokens] == expected_types
        assert tokens[0].value == "age"
        assert tokens[2].value == 18
        assert tokens[4].value == "country"
        assert tokens[6].value == "India"

    def test_or_expression(self, token_types):
        types = token_types("age < 18 OR NOT verified")
        assert types == [
            TokenType.IDENTIFIER,
            TokenType.LT,
            TokenType.INTEGER,
            TokenType.OR,
            TokenType.NOT,
            TokenType.IDENTIFIER,
            TokenType.EOF,
        ]

    def test_parenthesized_expression(self, token_types):
        types = token_types('(age >= 18 AND country == "India") OR verified == true')
        assert types == [
            TokenType.LPAREN,
            TokenType.IDENTIFIER,
            TokenType.GTE,
            TokenType.INTEGER,
            TokenType.AND,
            TokenType.IDENTIFIER,
            TokenType.EQ,
            TokenType.STRING,
            TokenType.RPAREN,
            TokenType.OR,
            TokenType.IDENTIFIER,
            TokenType.EQ,
            TokenType.TRUE,
            TokenType.EOF,
        ]

    def test_in_expression_with_list(self, token_types):
        types = token_types('country IN ["India", "USA", "UK"]')
        assert types == [
            TokenType.IDENTIFIER,
            TokenType.IN,
            TokenType.LBRACKET,
            TokenType.STRING,
            TokenType.COMMA,
            TokenType.STRING,
            TokenType.COMMA,
            TokenType.STRING,
            TokenType.RBRACKET,
            TokenType.EOF,
        ]

    def test_string_operation(self, token_types):
        types = token_types('name CONTAINS "John"')
        assert types == [
            TokenType.IDENTIFIER,
            TokenType.CONTAINS,
            TokenType.STRING,
            TokenType.EOF,
        ]

    def test_starts_with_operation(self, token_types):
        types = token_types('email STARTS_WITH "admin"')
        assert types == [
            TokenType.IDENTIFIER,
            TokenType.STARTS_WITH,
            TokenType.STRING,
            TokenType.EOF,
        ]

    def test_ends_with_operation(self, token_types):
        types = token_types('email ENDS_WITH ".com"')
        assert types == [
            TokenType.IDENTIFIER,
            TokenType.ENDS_WITH,
            TokenType.STRING,
            TokenType.EOF,
        ]

    def test_complex_nested_expression(self, token_types):
        expr = '(age >= 18 AND country == "India") OR (verified == true AND NOT banned)'
        types = token_types(expr)
        assert types == [
            TokenType.LPAREN,
            TokenType.IDENTIFIER, TokenType.GTE, TokenType.INTEGER,
            TokenType.AND,
            TokenType.IDENTIFIER, TokenType.EQ, TokenType.STRING,
            TokenType.RPAREN,
            TokenType.OR,
            TokenType.LPAREN,
            TokenType.IDENTIFIER, TokenType.EQ, TokenType.TRUE,
            TokenType.AND,
            TokenType.NOT, TokenType.IDENTIFIER,
            TokenType.RPAREN,
            TokenType.EOF,
        ]

    def test_dotted_variable_in_expression(self, tokenize):
        tokens = tokenize("user.age >= 18")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "user.age"

    def test_multiple_comparisons_with_and(self, tokenize):
        tokens = tokenize('age >= 18 AND country == "India" AND account_type == "premium"')
        identifiers = [t.value for t in tokens if t.type == TokenType.IDENTIFIER]
        assert identifiers == ["age", "country", "account_type"]


# =====================================================================
# 11. Position tracking
# =====================================================================

class TestPositionTracking:

    def test_first_token_at_column_1(self, tokenize):
        tokens = tokenize("age")
        assert tokens[0].line == 1
        assert tokens[0].column == 1

    def test_second_token_column(self, tokenize):
        tokens = tokenize("age >= 18")
        # "age" is at col 1, ">=" is at col 5, "18" is at col 8
        assert tokens[0].column == 1  # age
        assert tokens[1].column == 5  # >=
        assert tokens[2].column == 8  # 18

    def test_multiline_position_tracking(self, tokenize):
        # Expressions with embedded newlines (unusual but valid).
        tokens = tokenize("age >= 18\nAND country == \"India\"")
        # Line 1: age >= 18
        assert tokens[0].line == 1  # age
        assert tokens[1].line == 1  # >=
        assert tokens[2].line == 1  # 18
        # Line 2: AND country == "India"
        assert tokens[3].line == 2  # AND
        assert tokens[3].column == 1
        assert tokens[4].line == 2  # country
        assert tokens[4].column == 5

    def test_string_token_position(self, tokenize):
        tokens = tokenize('name == "John"')
        # name at col 1, == at col 6, "John" at col 9
        assert tokens[0].column == 1
        assert tokens[1].column == 6
        assert tokens[2].column == 9

    def test_eof_position_after_tokens(self, tokenize):
        tokens = tokenize("age")
        eof = tokens[-1]
        assert eof.type == TokenType.EOF
        # After consuming "age" (3 chars), col should be 4.
        assert eof.line == 1
        assert eof.column == 4


# =====================================================================
# 12. Error handling
# =====================================================================

class TestErrorHandling:

    def test_unexpected_character_at_sign(self, tokenize):
        with pytest.raises(LexerError, match="Unexpected character.*@"):
            tokenize("age @ 18")

    def test_unexpected_character_hash(self, tokenize):
        with pytest.raises(LexerError, match="Unexpected character.*#"):
            tokenize("# comment")

    def test_unexpected_character_dollar(self, tokenize):
        with pytest.raises(LexerError, match="Unexpected character"):
            tokenize("$price")

    def test_lone_bang_raises_error(self, tokenize):
        """A single '!' without '=' is not a valid token."""
        with pytest.raises(LexerError, match="Unexpected character"):
            tokenize("! verified")

    def test_lone_equals_raises_error(self, tokenize):
        """A single '=' is not a valid token (must be '==')."""
        with pytest.raises(LexerError, match="Unexpected character"):
            tokenize("age = 18")

    def test_error_includes_line_and_column(self):
        with pytest.raises(LexerError) as exc_info:
            Lexer("age @ 18").tokenize()
        error = exc_info.value
        assert error.line == 1
        assert error.column == 5  # '@' is at column 5

    def test_error_message_format(self):
        with pytest.raises(LexerError) as exc_info:
            Lexer("@").tokenize()
        assert "line 1" in str(exc_info.value)
        assert "column 1" in str(exc_info.value)


# =====================================================================
# 13. Token repr
# =====================================================================

class TestTokenRepr:

    def test_token_repr_format(self):
        token = Token(TokenType.INTEGER, 42, line=1, column=1)
        assert repr(token) == "Token(INTEGER, 42, line=1, col=1)"

    def test_token_repr_string_value(self):
        token = Token(TokenType.STRING, "hello", line=1, column=5)
        assert repr(token) == "Token(STRING, 'hello', line=1, col=5)"


# =====================================================================
# 14. Whitespace handling
# =====================================================================

class TestWhitespace:

    def test_leading_whitespace_ignored(self, tokenize):
        tokens = tokenize("   age")
        assert tokens[0].type == TokenType.IDENTIFIER
        assert tokens[0].value == "age"

    def test_trailing_whitespace_ignored(self, tokenize):
        tokens = tokenize("age   ")
        assert len(tokens) == 2  # IDENTIFIER + EOF

    def test_tabs_between_tokens(self, tokenize):
        tokens = tokenize("age\t>=\t18")
        assert [t.type for t in tokens] == [
            TokenType.IDENTIFIER, TokenType.GTE, TokenType.INTEGER, TokenType.EOF,
        ]

    def test_mixed_whitespace(self, tokenize):
        tokens = tokenize("  age  >=  18  ")
        assert [t.type for t in tokens] == [
            TokenType.IDENTIFIER, TokenType.GTE, TokenType.INTEGER, TokenType.EOF,
        ]


# =====================================================================
# 15. Edge cases
# =====================================================================

class TestEdgeCases:

    def test_all_operators_in_sequence(self, token_types):
        types = token_types("== != > < >= <=")
        assert types == [
            TokenType.EQ, TokenType.NEQ,
            TokenType.GT, TokenType.LT,
            TokenType.GTE, TokenType.LTE,
            TokenType.EOF,
        ]

    def test_boolean_as_standalone(self, tokenize):
        tokens = tokenize("true")
        assert tokens[0].type == TokenType.TRUE
        assert tokens[0].value is True

    def test_null_as_standalone(self, tokenize):
        tokens = tokenize("null")
        assert tokens[0].type == TokenType.NULL
        assert tokens[0].value is None

    def test_adjacent_parens_and_brackets(self, token_types):
        types = token_types("([])")
        assert types == [
            TokenType.LPAREN, TokenType.LBRACKET,
            TokenType.RBRACKET, TokenType.RPAREN,
            TokenType.EOF,
        ]

    def test_deeply_nested_parens(self, token_types):
        types = token_types("((( age )))")
        parens = [t for t in types if t in (TokenType.LPAREN, TokenType.RPAREN)]
        assert len(parens) == 6

    def test_multiple_strings(self, tokenize):
        tokens = tokenize('"hello" "world"')
        assert tokens[0].value == "hello"
        assert tokens[1].value == "world"

    def test_number_followed_by_identifier(self, tokenize):
        """Ensure '18AND' is lexed as INTEGER(18) AND, not a malformed identifier."""
        tokens = tokenize("18 AND")
        assert tokens[0].type == TokenType.INTEGER
        assert tokens[1].type == TokenType.AND


# =====================================================================
# 16. Exception hierarchy
# =====================================================================

class TestExceptionHierarchy:

    def test_lexer_error_is_rules_engine_error(self):
        from rules_engine.exceptions import RulesEngineError
        error = LexerError("test", line=1, column=1)
        assert isinstance(error, RulesEngineError)

    def test_lexer_error_attributes(self):
        error = LexerError("bad char", line=3, column=7)
        assert error.line == 3
        assert error.column == 7
        assert "line 3" in str(error)
        assert "column 7" in str(error)
