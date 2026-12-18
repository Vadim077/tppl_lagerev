from .errors import LexicalError
from .tokens import Token, TokenType


def _is_hex_digit(ch: str) -> bool:
    return ch in "0123456789abcdefABCDEF"


class Lexer:
    """Разбивает текст на токены"""

    WHITESPACE = " \t\r\n"

    KEYWORDS = {
        "leds": TokenType.LEDS,
        "set": TokenType.SET,
        "all": TokenType.ALL,
        "color": TokenType.COLOR,
        "brightness": TokenType.BRIGHTNESS,
        "on": TokenType.ON,
        "off": TokenType.OFF,
        "wait": TokenType.WAIT,
        "repeat": TokenType.REPEAT,
        "ms": TokenType.MS,
        "s": TokenType.S,
    }

    SINGLE_TOKENS = {
        ";": TokenType.SEMI,
        "%": TokenType.PERCENT,
        "{": TokenType.LBRACE,
        "}": TokenType.RBRACE,
    }

    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1

    def peek(self, offset: int = 0) -> str:
        """Смотрит символ впереди без сдвига"""
        idx = self.pos + offset
        return self.text[idx] if idx < len(self.text) else ""

    def advance(self) -> str:
        """Сдвигается на один символ вперёд"""
        ch = self.text[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def read_while(self, check) -> str:
        """Читает символы пока выполняется условие"""
        result = ""
        while self.peek() and check(self.peek()):
            result += self.advance()
        return result

    def skip_comment(self) -> None:
        """Пропускает комментарий до конца строки"""
        while self.peek() and self.peek() != "\n":
            self.advance()

    def read_number(self) -> Token:
        """Читает целое число"""
        line, col = self.line, self.column
        raw = self.read_while(lambda ch: "0" <= ch <= "9")
        return Token(TokenType.INT, int(raw), line, col)

    def read_word(self) -> Token:
        """Читает ключевое слово в нижнем регистре"""
        line, col = self.line, self.column
        word = self.read_while(lambda ch: ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_")
        token_type = self.KEYWORDS.get(word)
        if token_type is None:
            raise LexicalError(line, col, f"unknown identifier '{word}'")
        return Token(token_type, word, line, col)

    def read_color(self) -> Token:
        """Читает цвет #RRGGBB"""
        line, col = self.line, self.column
        self.advance()
        hex_part = self.read_while(lambda ch: ch.isalnum())
        if len(hex_part) != 6 or not all(_is_hex_digit(ch) for ch in hex_part):
            raise LexicalError(line, col, f"invalid color literal '#{hex_part}'")
        return Token(TokenType.COLOR_LITERAL, f"#{hex_part.upper()}", line, col)

    def read_single(self) -> Token:
        """Читает одиночный символ из таблицы"""
        line, col = self.line, self.column
        ch = self.advance()
        return Token(self.SINGLE_TOKENS[ch], ch, line, col)

    def tokenize(self) -> list[Token]:
        """Собирает весь текст в список токенов"""
        tokens: list[Token] = []

        while self.pos < len(self.text):
            ch = self.peek()

            if ch in self.WHITESPACE:
                self.advance()
            elif ch == "/" and self.peek(1) == "/":
                self.skip_comment()
            elif "0" <= ch <= "9":
                tokens.append(self.read_number())
            elif ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_":
                tokens.append(self.read_word())
            elif ch == "#":
                tokens.append(self.read_color())
            elif ch in self.SINGLE_TOKENS:
                tokens.append(self.read_single())
            else:
                raise LexicalError(self.line, self.column, f"unexpected character '{ch}'")

        tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return tokens
