from dataclasses import dataclass


Target = int | str  # Индекс светодиода или "all"


class ASTNode:
    """Базовый узел дерева"""

    pass


@dataclass
class Program(ASTNode):
    """Корневой узел программы"""

    led_count: int
    statements: list[ASTNode]
    line: int
    column: int


@dataclass
class SetColor(ASTNode):
    """Установка цвета"""

    target: Target
    color: str
    line: int
    column: int


@dataclass
class SetBrightness(ASTNode):
    """Установка яркости"""

    target: Target
    brightness: int
    line: int
    column: int


@dataclass
class TurnOn(ASTNode):
    """Включение светодиода"""

    target: Target
    line: int
    column: int


@dataclass
class TurnOff(ASTNode):
    """Выключение светодиода"""

    target: Target
    line: int
    column: int


@dataclass
class Wait(ASTNode):
    """Задержка на заданное время"""

    duration: int
    unit: str
    line: int
    column: int


@dataclass
class Repeat(ASTNode):
    """Повторение блока команд"""

    count: int
    statements: list[ASTNode]
    line: int
    column: int
