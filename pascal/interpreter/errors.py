class InterpreterError(Exception):
    """Базовая ошибка с позицией в тексте"""

    category = "error"

    def __init__(self, line: int, column: int, message: str) -> None:
        self.line = line
        self.column = column
        self.message = message
        super().__init__(f"{line}:{column}: {self.category}: {message}")


class LexicalError(InterpreterError):
    category = "lexical"


class SyntaxError_(InterpreterError):
    category = "syntax"


class RuntimeError_(InterpreterError):
    category = "runtime"
