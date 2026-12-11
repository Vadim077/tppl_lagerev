from .errors import LexicalError
from .tokens import Token, TokenType


class Lexer:
    """Разбивает текст программы на токены"""

    WHITESPACE = " \t\r\n"

    KEYWORDS = {
        "BEGIN": TokenType.BEGIN,
        "END": TokenType.END,
        'MOD': TokenType.OPERATOR,
        'PRINT': TokenType.PRINT,
    }

    SINGLE_TOKENS = {
        "+": TokenType.OPERATOR,
        "-": TokenType.OPERATOR,
        "*": TokenType.OPERATOR,
        "/": TokenType.OPERATOR,
        ";": TokenType.SEMI,
        "(": TokenType.LPAREN,
        ")": TokenType.RPAREN,
        ".": TokenType.DOT,
    }

    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1

    def peek(self, offset=0):
        """Смотрит символ впереди без сдвига"""
        idx = self.pos + offset
        return self.text[idx] if idx < len(self.text) else ""

    def advance(self):
        """Сдвигается на один символ вперёд"""
        ch = self.text[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def read_while(self, check):
        """Читает символы пока выполняется условие"""
        result = ""
        while self.peek() and check(self.peek()):
            result += self.advance()
        return result

    def read_number(self):
        """Читает целое или дробное число"""
        line, col = self.line, self.column
        raw = self.read_while(str.isdigit)

        # Точка считается частью числа только если за ней есть цифра
        if self.peek() == "." and self.peek(1).isdigit():
            raw += self.advance() + self.read_while(str.isdigit)
            return Token(TokenType.NUMBER, float(raw), line, col)

        return Token(TokenType.NUMBER, int(raw), line, col)

    def read_word(self):
        """Читает ключевое слово или имя переменной"""
        line, col = self.line, self.column
        word = self.read_while(lambda ch: ch.isalpha() or ch == "_")
        token_type = self.KEYWORDS.get(word.upper(), TokenType.ID)
        value = word.upper() if token_type != TokenType.ID else word
        return Token(token_type, value, line, col)

    def read_assign(self):
        """Читает оператор присваивания :="""
        line, col = self.line, self.column
        self.advance()
        if self.peek() != "=":
            raise LexicalError(line, col, "unexpected character ':'")
        self.advance()
        return Token(TokenType.ASSIGN, ":=", line, col)

    def read_single(self):
        """Читает одиночный символ из таблицы"""
        line, col = self.line, self.column
        ch = self.advance()
        return Token(self.SINGLE_TOKENS[ch], ch, line, col)

    def tokenize(self):
        """Собирает весь текст в список токенов"""
        tokens = []

        while self.pos < len(self.text):
            ch = self.peek()

            if ch in self.WHITESPACE:
                self.advance()
            elif ch.isdigit():
                tokens.append(self.read_number())
            elif ch.isalpha() or ch == "_":
                tokens.append(self.read_word())
            elif ch == ":":
                tokens.append(self.read_assign())
            elif ch in self.SINGLE_TOKENS:
                tokens.append(self.read_single())
            else:
                raise LexicalError(self.line, self.column, f"unexpected character '{ch}'")

        tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return tokens
