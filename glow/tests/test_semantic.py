import pytest

from interpreter.errors import SemanticError
from interpreter.parser import Parser
from interpreter.semantic import MAX_WAIT_MS, SemanticAnalyzer


def test_semantic_zero_leds():
    prog = Parser("leds 0;").parse()
    with pytest.raises(SemanticError) as exc:
        SemanticAnalyzer().analyze(prog)
    assert "количество светодиодов должно быть больше 0" in exc.value.format_messages()


def test_semantic_index_and_brightness_out_of_range():
    code = "leds 3;\nset 5 brightness 150%;"
    prog = Parser(code).parse()
    with pytest.raises(SemanticError) as exc:
        SemanticAnalyzer().analyze(prog)
    msg = exc.value.format_messages()
    assert "Строка 2: индекс светодиода 5 вне диапазона 0..2" in msg
    assert "Строка 2: яркость 150% вне диапазона 0-100%" in msg


def test_semantic_checks_repeat_zero_body():
    code = "leds 2;\nrepeat 0 { on 5; }"
    prog = Parser(code).parse()
    with pytest.raises(SemanticError) as exc:
        SemanticAnalyzer().analyze(prog)
    assert "Строка 2: индекс светодиода 5 вне диапазона 0..1" in exc.value.format_messages()


def test_semantic_wait_limit():
    code = f"leds 1;\nwait {MAX_WAIT_MS + 1}ms;"
    prog = Parser(code).parse()
    with pytest.raises(SemanticError) as exc:
        SemanticAnalyzer().analyze(prog)
    assert "превышает максимум" in exc.value.format_messages()
