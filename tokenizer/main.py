import sys


KEYWORDS = {"if", "else", "while", "return", "for", "def"}
OPERATORS = {"+", "-", "*", "/", "=", "<", ">"}
SEPARATORS = {"(", ")", "{", "}", ",", ";"}


class LexicalError(Exception):
    def __init__(self, message, line, column):
        super().__init__(message)
        self.line = line
        self.column = column


class Lexer:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.line = 1
        self.column = 1

    def peek(self):
        """Вернуть текущий символ, не переходя к следующему"""
        if self.pos < len(self.text):
            return self.text[self.pos]
        return ""

    def advance(self):
        """Вернуть текущий символ и перейти к следующему"""
        char = self.peek()
        if char == "":
            return ""

        self.pos += 1
        if char in "\r\n":
            if char == "\r" and self.peek() == "\n":
                self.pos += 1
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def skip_trivia(self):
        """Пропустить пробелы, переводы строк и комментарии"""
        while True:
            char = self.peek()
            if char == "":
                return
            if char.isspace():
                self.advance()
            elif char == "#":
                while self.peek() not in ("", "\r", "\n"):
                    self.advance()
            else:
                return

    def scan_word(self):
        start = self.pos
        while self.peek().isalnum() or self.peek() == "_":
            self.advance()

        value = self.text[start:self.pos]
        kind = "KEYWORD" if value in KEYWORDS else "IDENT"
        return kind, value

    def scan_number(self):
        start = self.pos
        while self.peek().isdigit():
            self.advance()

        kind = "INT"
        if self.peek() == ".":
            self.advance()
            if not self.peek().isdigit():
                raise LexicalError(
                    "expected a digit after decimal point",
                    self.line,
                    self.column,
                )
            kind = "FLOAT"
            while self.peek().isdigit():
                self.advance()

        return kind, self.text[start:self.pos]

    def scan_string(self):
        line, column = self.line, self.column
        self.advance()  # Открывающая кавычка
        start = self.pos

        while self.peek() not in ("", '"', "\r", "\n"):
            self.advance()

        if self.peek() != '"':
            raise LexicalError("unterminated string literal", line, column)

        value = self.text[start:self.pos]
        self.advance()  # Закрывающая кавычка
        return "STRING", value

    def scan_operator(self):
        value = self.advance()
        if value in "<>=" and self.peek() == "=":
            value += self.advance()
        return "OP", value

    def scan_token(self):
        line, column = self.line, self.column
        char = self.peek()

        if char.isalpha() or char == "_":
            kind, value = self.scan_word()
        elif char.isdigit():
            kind, value = self.scan_number()
        elif char == '"':
            kind, value = self.scan_string()
        elif char in OPERATORS:
            kind, value = self.scan_operator()
        elif char in SEPARATORS:
            kind, value = "SEP", self.advance()
        else:
            raise LexicalError(f"unexpected character {char!r}", line, column)

        return kind, value, line, column

    def tokenize(self):
        tokens = []
        while True:
            self.skip_trivia()
            if self.peek() == "":
                return tokens
            tokens.append(self.scan_token())


def tokenize(text):
    return Lexer(text).tokenize()


def main():
    if len(sys.argv) != 2:
        print("usage: python main.py <file>", file=sys.stderr)
        return 2

    path = sys.argv[1]
    try:
        with open(path, encoding="utf-8") as file:
            source = file.read()
        tokens = tokenize(source)
    except LexicalError as error:
        print(f"{path}:{error.line}:{error.column}: lexical: {error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeDecodeError) as error:
        print(error, file=sys.stderr)
        return 1

    for kind, value, line, column in tokens:
        print(f"({kind}, {value}, {line}:{column})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
