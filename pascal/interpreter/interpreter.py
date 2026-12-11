from typing import Any

from .ast_nodes import ASTNode, Assign, BinOp, Block, NoOp, Num, UnaryOp, Var, Print
from .errors import RuntimeError_
from .parser import Parser


Number = int | float


class NodeVisitor:
    """Базовый класс для обхода дерева"""

    def visit(self, node: ASTNode) -> Any:
        """Вызывает обработчик по имени класса узла"""
        method = getattr(self, f"visit_{type(node).__name__.lower()}", None)
        if method is None:
            raise NotImplementedError(f"Нет обработчика для {type(node).__name__}")
        return method(node)


class Interpreter(NodeVisitor):
    """Вычисляет дерево с учётом областей видимости"""

    def __init__(self) -> None:
        self.scopes: list[dict[str, Number]] = []

    def eval(self, code: str) -> dict[str, Number]:
        """Разбирает и выполняет всю программу"""
        tree = Parser(code).parse()
        return self.visit(tree)

    def visit_block(self, node: Block) -> dict[str, Number]:
        """Выполняет блок в новой области видимости"""
        scope: dict[str, Number] = {}
        self.scopes.append(scope)
        try:
            for statement in node.statements:
                self.visit(statement)
            # Возвращаем словарь до удаления, чтобы сохранить корневую область
            return scope
        finally:
            self.scopes.pop()

    def visit_noop(self, node: NoOp) -> None:
        """Пропускает пустой оператор"""
        return None

    def visit_assign(self, node: Assign) -> None:
        """Записывает значение в переменную"""
        name = str(node.var.token.value)
        value = self.visit(node.expr)
        for scope in reversed(self.scopes):
            if name in scope:
                scope[name] = value
                return
        self.scopes[-1][name] = value

    def visit_var(self, node: Var) -> Number:
        """Ищет значение переменной по областям видимости"""
        name = str(node.token.value)
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise RuntimeError_(node.token.line, node.token.column, f"undefined variable '{name}'")

    def visit_num(self, node: Num) -> Number:
        """Возвращает значение числа"""
        return node.token.value

    def visit_unaryop(self, node: UnaryOp) -> Number:
        """Применяет унарный плюс или минус"""
        value = self.visit(node.expr)
        return +value if node.op.value == "+" else -value

    def visit_binop(self, node: BinOp) -> Number:
        """Вычисляет бинарную арифметическую операцию"""
        left = self.visit(node.left)
        right = self.visit(node.right)

        match node.op.value:
            case "+":
                return left + right
            case "-":
                return left - right
            case "*":
                return left * right
            case "/":
                if right == 0:
                    raise RuntimeError_(node.op.line, node.op.column, "division by zero")
                return left / right
            case "MOD":
                if right == 0:
                    raise RuntimeError_(node.op.line, node.op.column, "division by zero")
                return int(left) % int(right)

    def visit_print(self, node: Print) -> None:
        value = self.visit(node.expr)
        print(value)