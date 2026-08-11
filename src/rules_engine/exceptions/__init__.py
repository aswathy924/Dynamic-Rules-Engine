
from __future__ import annotations


class RulesEngineError(Exception):
    """Base exception for all rules-engine errors.

    Attributes:
        message: A human-readable description of the error.
    """

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)

    def __str__(self) -> str:
        return self.message

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.message!r})"


class LexerError(RulesEngineError):
    """Raised when the lexer encounters invalid input.

    Attributes:
        message: Description of the lexical error.
        line: 1-based line number where the error occurred.
        column: 1-based column number where the error occurred.
    """

    def __init__(self, message: str, line: int, column: int) -> None:
        self.line = line
        self.column = column
        full_message = f"Lexer error at line {line}, column {column}: {message}"
        super().__init__(full_message)


class ParserError(RulesEngineError):
    """Raised when the parser encounters a syntax error.

    Attributes:
        message: Description of the syntax error.
        line: 1-based line number where the error occurred.
        column: 1-based column number where the error occurred.
    """

    def __init__(self, message: str, line: int, column: int) -> None:
        self.line = line
        self.column = column
        full_message = f"Syntax error at line {line}, column {column}: {message}"
        super().__init__(full_message)


class EvaluationError(RulesEngineError):
    """Raised when the evaluator encounters a runtime error.

    Attributes:
        message: Description of the evaluation error.
    """


class ValidationError(RulesEngineError):
    """Raised when rule validation fails.

    Attributes:
        message: Description of the validation failure.
        errors: Optional list of individual validation error messages.
    """

    def __init__(self, message: str, errors: list[str] | None = None) -> None:
        self.errors = errors or []
        super().__init__(message)
