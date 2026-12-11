from .ast_nodes import Assign, BinOp, Block, NoOp, Num, UnaryOp, Var, Print
from .errors import SyntaxError_
from .lexer import Lexer
from .tokens import TokenType


class Parser:
    """Строит дерево разбора из токенов"""

    def __init__(self, text):
        self.tokens = Lexer(text).tokenize()
        self.pos = 0

    @property
    def current(self):
        """Возвращает текущий токен"""
        return self.tokens[self.pos]

    def eat(self, token_type, expected=None):
        """Проверяет токен и идёт дальше"""
        tok = self.current
        if tok.type == token_type:
            self.pos += 1
            return tok

        label = expected or token_type.name
        raise SyntaxError_(tok.line, tok.column, f"expected {label}")

    def parse(self):
        """Запускает разбор всей программы"""
        return self.program()

    def program(self):
        """Разбирает главный блок и точку в конце"""
        node = self.complex_statement()
        self.eat(TokenType.DOT, "'.'")
        if self.current.type != TokenType.EOF:
            raise SyntaxError_(
                self.current.line,
                self.current.column,
                f"unexpected token {self.current.value!r} after '.'",
            )
        return node

    def complex_statement(self):
        """Разбирает блок BEGIN ... END"""
        self.eat(TokenType.BEGIN, "'BEGIN'")
        statements = self.statement_list()
        self.eat(TokenType.END, "'END'")
        return Block(statements)

    def statement_list(self):
        """Разбирает список операторов через ;"""
        nodes = [self.statement()]
        while self.current.type == TokenType.SEMI:
            self.eat(TokenType.SEMI, "';'")
            nodes.append(self.statement())
        if self.current.type in (TokenType.BEGIN, TokenType.ID, TokenType.PRINT):
            raise SyntaxError_(self.current.line, self.current.column, "expected ';'")
        return nodes

    def statement(self):
        """Разбирает один оператор или пустую строку"""
        if self.current.type == TokenType.BEGIN:
            return self.complex_statement()

        if self.current.type == TokenType.PRINT:
            return self.print_statement()
        
        if self.current.type == TokenType.ID:
            return self.assignment()
        return NoOp()

    def print_statement(self):
        self.eat(TokenType.PRINT, "'PRINT'")
        return Print(self.expr())

    def assignment(self):
        """Разбирает присваивание вида x := expr"""
        var = self.variable()
        self.eat(TokenType.ASSIGN, "':='")
        return Assign(var, self.expr())

    def variable(self):
        """Разбирает имя переменной"""
        return Var(self.eat(TokenType.ID, "identifier"))

    def _binary(self, next_rule, operators):
        """Разбирает цепочку одинаковых по приоритету операций"""
        node = next_rule()
        while self.current.type == TokenType.OPERATOR and self.current.value in operators:
            op = self.eat(TokenType.OPERATOR)
            node = BinOp(node, op, next_rule())
        return node

    def expr(self):
        """Разбирает сложение и вычитание"""
        return self._binary(self.term, ("+", "-"))

    def term(self):
        """Разбирает умножение, деление и MOD"""
        return self._binary(self.factor, ("*", "/", "MOD"))
    

    def factor(self):
        """Разбирает число, скобки, переменную или знак"""
        tok = self.current

        if tok.type == TokenType.OPERATOR and tok.value in ("+", "-"):
            return UnaryOp(self.eat(TokenType.OPERATOR), self.factor())

        if tok.type == TokenType.NUMBER:
            return Num(self.eat(TokenType.NUMBER))

        if tok.type == TokenType.LPAREN:
            self.eat(TokenType.LPAREN)
            node = self.expr()
            self.eat(TokenType.RPAREN, "')'")
            return node

        if tok.type == TokenType.ID:
            return self.variable()

        raise SyntaxError_(tok.line, tok.column, f"unexpected token {tok.value!r} in expression")
