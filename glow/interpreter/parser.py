from .ast_nodes import (
    ASTNode,
    Program,
    Repeat,
    SetBrightness,
    SetColor,
    Target,
    TurnOff,
    TurnOn,
    Wait,
)
from .errors import SyntaxError_
from .lexer import Lexer
from .tokens import Token, TokenType


class Parser:
    """Строит AST-дерево рекурсивным спуском"""

    def __init__(self, text: str) -> None:
        self.tokens = Lexer(text).tokenize()
        self.pos = 0

    @property
    def current(self) -> Token:
        """Возвращает текущий токен"""
        return self.tokens[self.pos]

    def eat(self, token_type: TokenType, expected: str | None = None) -> Token:
        """Проверяет текущий токен и сдвигается дальше"""
        tok = self.current
        if tok.type == token_type:
            self.pos += 1
            return tok

        label = expected or token_type.name
        raise SyntaxError_(tok.line, tok.column, f"expected {label}")

    def parse(self) -> Program:
        """Запускает разбор всей программы"""
        return self.program()

    def program(self) -> Program:
        """Разбирает заголовок leds N; и команды"""
        leds_tok = self.eat(TokenType.LEDS, "'leds'")
        count_tok = self.eat(TokenType.INT, "integer")
        self.eat(TokenType.SEMI, "';'")

        statements: list[ASTNode] = []
        while self.current.type != TokenType.EOF:
            statements.append(self.statement())

        return Program(int(count_tok.value), statements, leds_tok.line, leds_tok.column)

    def statement(self) -> ASTNode:
        """Разбирает одну команду"""
        tok = self.current

        if tok.type == TokenType.SET:
            return self.set_statement()
        if tok.type == TokenType.ON:
            return self.turn_on()
        if tok.type == TokenType.OFF:
            return self.turn_off()
        if tok.type == TokenType.WAIT:
            return self.wait()
        if tok.type == TokenType.REPEAT:
            return self.repeat()

        raise SyntaxError_(tok.line, tok.column, f"unexpected token {tok.value!r}")

    def target(self) -> Target:
        """Читает all или индекс светодиода"""
        tok = self.current
        if tok.type == TokenType.ALL:
            self.eat(TokenType.ALL)
            return "all"
        if tok.type == TokenType.INT:
            self.eat(TokenType.INT)
            return int(tok.value)
        raise SyntaxError_(tok.line, tok.column, "expected 'all' or led index")

    def set_statement(self) -> ASTNode:
        """Разбирает команду set"""
        set_tok = self.eat(TokenType.SET, "'set'")
        target = self.target()

        if self.current.type == TokenType.COLOR:
            self.eat(TokenType.COLOR)
            color_tok = self.eat(TokenType.COLOR_LITERAL, "color literal")
            self.eat(TokenType.SEMI, "';'")
            return SetColor(target, str(color_tok.value), set_tok.line, set_tok.column)

        if self.current.type == TokenType.BRIGHTNESS:
            self.eat(TokenType.BRIGHTNESS)
            val_tok = self.eat(TokenType.INT, "integer")
            self.eat(TokenType.PERCENT, "'%'")
            self.eat(TokenType.SEMI, "';'")
            return SetBrightness(target, int(val_tok.value), set_tok.line, set_tok.column)

        raise SyntaxError_(self.current.line, self.current.column, "expected 'color' or 'brightness'")

    def turn_on(self) -> TurnOn:
        """Разбирает команду on"""
        tok = self.eat(TokenType.ON, "'on'")
        target = self.target()
        self.eat(TokenType.SEMI, "';'")
        return TurnOn(target, tok.line, tok.column)

    def turn_off(self) -> TurnOff:
        """Разбирает команду off"""
        tok = self.eat(TokenType.OFF, "'off'")
        target = self.target()
        self.eat(TokenType.SEMI, "';'")
        return TurnOff(target, tok.line, tok.column)

    def wait(self) -> Wait:
        """Разбирает команду wait"""
        tok = self.eat(TokenType.WAIT, "'wait'")
        dur_tok = self.eat(TokenType.INT, "integer")
        unit_tok = self.current
        if unit_tok.type not in (TokenType.MS, TokenType.S):
            raise SyntaxError_(unit_tok.line, unit_tok.column, "expected 'ms' or 's'")
        self.pos += 1
        self.eat(TokenType.SEMI, "';'")
        return Wait(int(dur_tok.value), str(unit_tok.value), tok.line, tok.column)

    def repeat(self) -> Repeat:
        """Разбирает цикл repeat"""
        tok = self.eat(TokenType.REPEAT, "'repeat'")
        count_tok = self.eat(TokenType.INT, "integer")
        self.eat(TokenType.LBRACE, "'{'")

        statements: list[ASTNode] = []
        while self.current.type not in (TokenType.RBRACE, TokenType.EOF):
            statements.append(self.statement())

        self.eat(TokenType.RBRACE, "'}'")
        return Repeat(int(count_tok.value), statements, tok.line, tok.column)
