from __future__ import annotations

from enum import Enum, auto


class TokenType(Enum):
    """Enumeration of all token types in the expression language."""

    # --- Literals ---
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()

    # --- Identifiers ---
    IDENTIFIER = auto()

    # --- Comparison operators ---
    EQ = auto()       # ==
    NEQ = auto()      # !=
    GT = auto()       # >
    LT = auto()       # <
    GTE = auto()      # >=
    LTE = auto()      # <=

    # --- Logical operators ---
    AND = auto()
    OR = auto()
    NOT = auto()

    # --- Membership ---
    IN = auto()

    # --- String operations ---
    CONTAINS = auto()
    STARTS_WITH = auto()
    ENDS_WITH = auto()

    # --- Grouping & punctuation ---
    LPAREN = auto()   # (
    RPAREN = auto()   # )
    LBRACKET = auto() # [
    RBRACKET = auto() # ]
    COMMA = auto()    # ,

    # --- Control ---
    EOF = auto()
