from dataclasses import dataclass
import time
from typing import Any, Callable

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
from .device import SerialDevice, build_frame
from .led import Led
from .parser import Parser
from .semantic import SemanticAnalyzer


@dataclass
class ExecutionResult:
    """Результат выполнения программы Glow"""

    trace: list[str]
    total_ms: int
    leds: list[Led]
    frames: list[str]


class NodeVisitor:
    """Базовый класс обхода AST"""

    def visit(self, node: ASTNode) -> Any:
        """Вызывает обработчик по имени узла"""
        method = getattr(self, f"visit_{type(node).__name__.lower()}", None)
        if method is None:
            raise NotImplementedError(f"Нет обработчика для {type(node).__name__}")
        return method(node)


class Interpreter(NodeVisitor):
    """Выполняет программу на симуляторе или плате"""

    def __init__(
        self,
        device: SerialDevice | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.device = device
        self.sleep_fn = sleep_fn
        self.leds: list[Led] = []
        self.time_ms = 0
        self.trace: list[str] = []
        self.frames: list[str] = []

    def run(self, code: str) -> ExecutionResult:
        """Запускает парсинг, проверку и выполнение"""
        tree = Parser(code).parse()
        SemanticAnalyzer().analyze(tree)
        self.visit(tree)
        return ExecutionResult(
            trace=self.trace,
            total_ms=self.time_ms,
            leds=self.leds,
            frames=self.frames,
        )

    def _indices(self, target: Target) -> list[int]:
        """Возвращает индексы нужных светодиодов"""
        if target == "all":
            return list(range(len(self.leds)))
        return [int(target)]

    def _record_and_send(self, indices: list[int]) -> None:
        """Пишет трассу и шлёт кадр"""
        for idx in indices:
            self.trace.append(f"{self.time_ms}ms: {self.leds[idx].format_state(idx)}")

        if self.device is not None:
            frame = build_frame(self.leds)
            self.device.send_frame(frame)
            self.frames.append(frame)

    def visit_program(self, node: Program) -> None:
        """Создаёт светодиоды и запускает команды"""
        self.leds = [Led() for _ in range(node.led_count)]
        self.time_ms = 0
        self.trace = []
        self.frames = []

        self._record_and_send(list(range(node.led_count)))
        for stmt in node.statements:
            self.visit(stmt)

    def visit_setcolor(self, node: SetColor) -> None:
        """Задаёт цвет без включения"""
        indices = self._indices(node.target)
        for idx in indices:
            self.leds[idx].color = node.color
        self._record_and_send(indices)

    def visit_setbrightness(self, node: SetBrightness) -> None:
        """Задаёт яркость без включения"""
        indices = self._indices(node.target)
        for idx in indices:
            self.leds[idx].brightness = node.brightness
        self._record_and_send(indices)

    def visit_turnon(self, node: TurnOn) -> None:
        """Включает выбранные светодиоды"""
        indices = self._indices(node.target)
        for idx in indices:
            self.leds[idx].is_on = True
        self._record_and_send(indices)

    def visit_turnoff(self, node: TurnOff) -> None:
        """Выключает светодиоды, сохраняя настройки"""
        indices = self._indices(node.target)
        for idx in indices:
            self.leds[idx].is_on = False
        self._record_and_send(indices)

    def visit_wait(self, node: Wait) -> None:
        """Считает время или ждёт на плате"""
        ms = node.duration * 1000 if node.unit == "s" else node.duration
        self.time_ms += ms
        if self.device is not None and ms > 0:
            self.sleep_fn(ms / 1000.0)

    def visit_repeat(self, node: Repeat) -> None:
        """Повторяет блок заданное число раз"""
        for _ in range(node.count):
            for stmt in node.statements:
                self.visit(stmt)
