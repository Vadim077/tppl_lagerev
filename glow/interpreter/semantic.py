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
from .errors import SemanticError


MAX_WAIT_MS = 60_000


class SemanticAnalyzer:
    """Проверяет семантику программы до запуска"""

    def __init__(self, max_wait_ms: int = MAX_WAIT_MS) -> None:
        self.max_wait_ms = max_wait_ms
        self.led_count = 0
        self.errors: list[str] = []

    def analyze(self, program: Program) -> None:
        """Проверяет всю программу целиком"""
        self.led_count = program.led_count
        self.errors = []

        if self.led_count <= 0:
            self.errors.append(
                f"Строка {program.line}: количество светодиодов должно быть больше 0"
            )

        for stmt in program.statements:
            self._check_statement(stmt)

        if self.errors:
            raise SemanticError(self.errors, line=program.line, column=program.column)

    def _check_target(self, target: Target, line: int) -> None:
        """Проверяет индекс светодиода в 0..N-1"""
        if target == "all" or self.led_count <= 0:
            return
        if not (0 <= int(target) < self.led_count):
            self.errors.append(
                f"Строка {line}: индекс светодиода {target} вне диапазона 0..{self.led_count - 1}"
            )

    def _check_statement(self, node: ASTNode) -> None:
        """Проверяет одну команду"""
        if isinstance(node, (SetColor, TurnOn, TurnOff)):
            self._check_target(node.target, node.line)
        elif isinstance(node, SetBrightness):
            self._check_target(node.target, node.line)
            if not (0 <= node.brightness <= 100):
                self.errors.append(
                    f"Строка {node.line}: яркость {node.brightness}% вне диапазона 0-100%"
                )
        elif isinstance(node, Wait):
            ms = node.duration * 1000 if node.unit == "s" else node.duration
            if ms > self.max_wait_ms:
                self.errors.append(
                    f"Строка {node.line}: длительность {ms}ms превышает максимум {self.max_wait_ms}ms"
                )
        elif isinstance(node, Repeat):
            for child in node.statements:
                self._check_statement(child)
