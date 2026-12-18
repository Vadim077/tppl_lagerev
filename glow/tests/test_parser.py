import pytest

from interpreter.ast_nodes import Program, Repeat, SetBrightness, SetColor, TurnOff, TurnOn, Wait
from interpreter.errors import SyntaxError_
from interpreter.parser import Parser


def test_parse_full_program():
    code = (
        "leds 3;\n"
        "set all color #00AAFF;\n"
        "set 1 brightness 80%;\n"
        "repeat 2 { on 1; wait 300ms; off 1; }\n"
    )
    prog = Parser(code).parse()
    assert isinstance(prog, Program)
    assert prog.led_count == 3
    assert isinstance(prog.statements[0], SetColor)
    assert isinstance(prog.statements[1], SetBrightness)
    assert isinstance(prog.statements[2], Repeat)
    assert isinstance(prog.statements[2].statements[0], TurnOn)
    assert isinstance(prog.statements[2].statements[1], Wait)
    assert isinstance(prog.statements[2].statements[2], TurnOff)


@pytest.mark.parametrize(
    "bad_code,expected",
    [
        ("set 0 color #FF0000;", "1:1: syntax: expected 'leds'"),
        ("leds 2\non 0;", "2:1: syntax: expected ';'"),
        ("leds 2; on ;", "1:12: syntax: expected 'all' or led index"),
        ("leds 2; set 0 on;", "1:15: syntax: expected 'color' or 'brightness'"),
        ("leds 2; wait 100;", "1:17: syntax: expected 'ms' or 's'"),
        ("leds 2; repeat 2 { on 0;", "1:25: syntax: expected '}'"),
        ("leds 2; 123;", "1:9: syntax: unexpected token 123"),
    ],
)
def test_syntax_errors_with_positions(bad_code, expected):
    with pytest.raises(SyntaxError_) as exc:
        Parser(bad_code).parse()
    assert str(exc.value) == expected
