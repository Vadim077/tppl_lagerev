from interpreter.errors import LexicalError, RuntimeError_, SemanticError, SyntaxError_


def test_error_formatting():
    assert str(LexicalError(1, 5, "bad char")) == "1:5: lexical: bad char"
    assert str(SyntaxError_(2, 3, "expected ';'")) == "2:3: syntax: expected ';'"
    assert str(RuntimeError_(3, 1, "device err")) == "3:1: runtime: device err"


def test_semantic_error_messages():
    err = SemanticError(["Строка 2: ошибка 1", "Строка 3: ошибка 2"], line=1, column=1)
    assert err.format_messages() == "Строка 2: ошибка 1\nСтрока 3: ошибка 2"
