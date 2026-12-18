class GlowError(Exception):
    """Базовая ошибка с координатами"""

    category = "error"

    def __init__(self, line: int, column: int, message: str) -> None:
        self.line = line
        self.column = column
        self.message = message
        super().__init__(f"{line}:{column}: {self.category}: {message}")


class LexicalError(GlowError):
    """Лексическая ошибка"""

    category = "lexical"


class SyntaxError_(GlowError):
    """Синтаксическая ошибка"""

    category = "syntax"


class SemanticError(GlowError):
    """Ошибка семантической проверки"""

    category = "semantic"

    def __init__(self, messages: list[str], line: int = 1, column: int = 1) -> None:
        self.messages = messages
        super().__init__(line, column, "\n".join(messages))

    def format_messages(self) -> str:
        """Склеивает все ошибки построчно"""
        return "\n".join(self.messages)


class RuntimeError_(GlowError):
    """Ошибка выполнения или порта"""

    category = "runtime"
