from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Типы токенов"""

    LEDS = auto()
    SET = auto()
    ALL = auto()
    COLOR = auto()
    BRIGHTNESS = auto()
    ON = auto()
    OFF = auto()
    WAIT = auto()
    REPEAT = auto()
    MS = auto()
    S = auto()
    INT = auto()
    COLOR_LITERAL = auto()
    SEMI = auto()
    PERCENT = auto()
    LBRACE = auto()
    RBRACE = auto()
    EOF = auto()


@dataclass
class Token:
    """Токен с типом и позицией"""

    type: TokenType
    value: str | int
    line: int
    column: int
