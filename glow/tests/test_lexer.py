import pytest

from interpreter.errors import LexicalError
from interpreter.lexer import Lexer
from interpreter.tokens import TokenType


def test_tokenize_valid_program_with_comments_and_compact_units():
    code = (
        "// начало программы\n"
        "leds 8;\n"
        "set 0 color #ff00aa;\n"
        "set all brightness 50%;\n"
        "wait 500ms;\n"
        "wait 1 s;\n"
        "repeat 2 { on 0; off all; }"
    )
    tokens = Lexer(code).tokenize()
    types = [t.type for t in tokens]
    assert types == [
        TokenType.LEDS, TokenType.INT, TokenType.SEMI,
        TokenType.SET, TokenType.INT, TokenType.COLOR, TokenType.COLOR_LITERAL, TokenType.SEMI,
        TokenType.SET, TokenType.ALL, TokenType.BRIGHTNESS, TokenType.INT, TokenType.PERCENT, TokenType.SEMI,
        TokenType.WAIT, TokenType.INT, TokenType.MS, TokenType.SEMI,
        TokenType.WAIT, TokenType.INT, TokenType.S, TokenType.SEMI,
        TokenType.REPEAT, TokenType.INT, TokenType.LBRACE,
        TokenType.ON, TokenType.INT, TokenType.SEMI,
        TokenType.OFF, TokenType.ALL, TokenType.SEMI,
        TokenType.RBRACE,
        TokenType.EOF,
    ]
    assert tokens[6].value == "#FF00AA"


@pytest.mark.parametrize(
    "bad_code,expected_pos",
    [
        ("leds 1; set 0 color #FFF;", "1:21"),
        ("leds 1; set 0 color #1234567;", "1:21"),
        ("leds 1; set 0 color #GGGGGG;", "1:21"),
        ("LEDS 1;", "1:1"),
        ("leds 1; @", "1:9"),
        ("leds 1; /", "1:9"),
    ],
)
def test_lexer_errors(bad_code, expected_pos):
    with pytest.raises(LexicalError) as exc:
        Lexer(bad_code).tokenize()
    assert str(exc.value).startswith(expected_pos)
