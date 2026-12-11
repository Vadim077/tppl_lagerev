from pathlib import Path
from unittest.mock import mock_open, patch
import pytest

from main import LexicalError, main, tokenize


def pairs(source: str) -> list[tuple[str, str, int, int]]:
    return tokenize(source)


def test_keywords_identifiers_and_numbers() -> None:
    assert pairs("if else while return for def name _x value123 10 2.5") == [
        ("KEYWORD", "if", 1, 1),
        ("KEYWORD", "else", 1, 4),
        ("KEYWORD", "while", 1, 9),
        ("KEYWORD", "return", 1, 15),
        ("KEYWORD", "for", 1, 22),
        ("KEYWORD", "def", 1, 26),
        ("IDENT", "name", 1, 30),
        ("IDENT", "_x", 1, 35),
        ("IDENT", "value123", 1, 38),
        ("INT", "10", 1, 47),
        ("FLOAT", "2.5", 1, 50),
    ]


def test_operators_and_separators() -> None:
    assert pairs("+ - * / = < > == <= >= ( ) { } , ;") == [
        ("OP", "+", 1, 1),
        ("OP", "-", 1, 3),
        ("OP", "*", 1, 5),
        ("OP", "/", 1, 7),
        ("OP", "=", 1, 9),
        ("OP", "<", 1, 11),
        ("OP", ">", 1, 13),
        ("OP", "==", 1, 15),
        ("OP", "<=", 1, 18),
        ("OP", ">=", 1, 21),
        ("SEP", "(", 1, 24),
        ("SEP", ")", 1, 26),
        ("SEP", "{", 1, 28),
        ("SEP", "}", 1, 30),
        ("SEP", ",", 1, 32),
        ("SEP", ";", 1, 34),
    ]


def test_strings_comments_and_positions() -> None:
    source = 'x = "hello world" # ignored\n\treturn x'
    assert pairs(source) == [
        ("IDENT", "x", 1, 1),
        ("OP", "=", 1, 3),
        ("STRING", "hello world", 1, 5),
        ("KEYWORD", "return", 2, 2),
        ("IDENT", "x", 2, 9),
    ]


def test_crlf_newlines() -> None:
    assert pairs("x\r\ny") == [
        ("IDENT", "x", 1, 1),
        ("IDENT", "y", 2, 1),
    ]


def test_unexpected_character() -> None:
    with pytest.raises(LexicalError, match="unexpected character '@'"):
        tokenize("a @ b")


def test_unterminated_string() -> None:
    with pytest.raises(LexicalError, match="unterminated string literal"):
        tokenize('"hello')


def test_invalid_float() -> None:
    with pytest.raises(LexicalError, match="expected a digit"):
        tokenize("10.")


def test_cli_success_and_error(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source_file = Path("input.txt")
    monkeypatch.setattr("sys.argv", ["main.py", str(source_file)])
    with patch("builtins.open", mock_open(read_data="x = 2")):
        assert main() == 0
    assert capsys.readouterr().out.splitlines() == [
        "(IDENT, x, 1:1)",
        "(OP, =, 1:3)",
        "(INT, 2, 1:5)",
    ]

    with patch("builtins.open", mock_open(read_data="a @ b")):
        assert main() == 1
    assert capsys.readouterr().err == (
        f"{source_file}:1:3: lexical: unexpected character '@'\n"
    )


def test_cli_missing_file(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sys.argv", ["main.py", "missing-input.txt"])
    with patch("builtins.open", side_effect=OSError("file not found")):
        assert main() == 1
    assert capsys.readouterr().err == "file not found\n"