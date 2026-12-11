from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    BEGIN = auto()
    END = auto()
    ID = auto()
    NUMBER = auto()
    OPERATOR = auto()
    ASSIGN = auto()
    SEMI = auto()
    LPAREN = auto()
    RPAREN = auto()
    DOT = auto()
    EOF = auto()
    PRINT= auto()
    MOD = auto()

@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str | int | float
    line: int
    column: int
