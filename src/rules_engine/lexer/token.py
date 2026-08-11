from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from rules_engine.lexer.token_types import TokenType


@dataclass(frozen=True, slots=True)
class Token:
    """A single lexical token from the expression source.

    Attributes:
        type: The kind of token (e.g., ``TokenType.INTEGER``).
        value: The extracted value. For ``INTEGER`` this is an ``int``,
            for ``FLOAT`` a ``float``, for ``STRING`` the unquoted string
            content (with escape sequences resolved), for keywords/operators
            the canonical string representation (e.g., ``"AND"``).
        line: 1-based line number in the source where this token starts.
        column: 1-based column number in the source where this token starts.
    """

    type: TokenType
    value: Any
    line: int
    column: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, line={self.line}, col={self.column})"
