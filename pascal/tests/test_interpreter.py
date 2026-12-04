import json
import os
import subprocess
import sys

import pytest

from interpreter.ast_nodes import ASTNode
from interpreter.cli import main
from interpreter.errors import LexicalError, RuntimeError_, SyntaxError_
from interpreter.interpreter import Interpreter
from interpreter.lexer import Lexer
from interpreter.tokens import TokenType


def eval_code(source: str) -> dict[str, int | float]:
    return Interpreter().eval(source)


def test_lexer_keywords_and_case_sensitivity():
    tokens = Lexer("bEgIn x := 1; X := 2; _var := 3 eNd.").tokenize()
    assert tokens[0].type == TokenType.BEGIN
    assert (tokens[1].type, tokens[1].value) == (TokenType.ID, "x")
    assert (tokens[5].type, tokens[5].value) == (TokenType.ID, "X")
    assert (tokens[9].type, tokens[9].value) == (TokenType.ID, "_var")
    assert tokens[12].type == TokenType.END
    assert tokens[13].type == TokenType.DOT
    assert tokens[14].type == TokenType.EOF


def test_lexer_numbers_and_dots():
    tokens = Lexer("12 0.5 .5 5.").tokenize()
    assert (tokens[0].type, tokens[0].value) == (TokenType.NUMBER, 12)
    assert type(tokens[0].value) is int
    assert (tokens[1].type, tokens[1].value) == (TokenType.NUMBER, 0.5)
    assert type(tokens[1].value) is float
    assert tokens[2].type == TokenType.DOT
    assert (tokens[3].type, tokens[3].value) == (TokenType.NUMBER, 5)
    assert (tokens[4].type, tokens[4].value) == (TokenType.NUMBER, 5)
    assert tokens[5].type == TokenType.DOT


def test_lexer_lone_colon_error():
    with pytest.raises(LexicalError) as exc:
        Lexer("BEGIN x : 1 END.").tokenize()
    assert str(exc.value) == "1:9: lexical: unexpected character ':'"


def test_lexer_invalid_character():
    with pytest.raises(LexicalError) as exc:
        Lexer("BEGIN\n  x := @\nEND.").tokenize()
    assert str(exc.value) == "2:8: lexical: unexpected character '@'"


@pytest.mark.parametrize(
    "source,expected",
    [
        ("BEGIN END.", {}),
        ("BEGIN ; ; END.", {}),
        ("BEGIN x := 1; END.", {"x": 1}),
        ("begin x := 1; X := 2 end.", {"x": 1, "X": 2}),
    ],
)
def test_empty_statements_and_case(source, expected):
    assert eval_code(source) == expected


def test_missing_semicolon_between_assignments():
    source = "BEGIN\n  x := 1\n  y := 2\nEND."
    with pytest.raises(SyntaxError_) as exc:
        eval_code(source)
    assert str(exc.value) == "3:3: syntax: expected ';'"


def test_missing_semicolon_before_nested_begin():
    with pytest.raises(SyntaxError_) as exc:
        eval_code("BEGIN x := 1 BEGIN y := 2 END END.")
    assert "syntax: expected ';'" in str(exc.value)


def test_missing_dot_at_eof():
    with pytest.raises(SyntaxError_) as exc:
        eval_code("BEGIN END")
    assert str(exc.value) == "1:10: syntax: expected '.'"


def test_unexpected_token_after_dot():
    with pytest.raises(SyntaxError_) as exc:
        eval_code("BEGIN END. x := 1")
    assert "syntax: unexpected token 'x' after '.'" in str(exc.value)


@pytest.mark.parametrize(
    "bad_source",
    [
        "BEGIN x := (1 + 2 END.",
        "BEGIN x := + END.",
        "BEGIN x := 1e3 END.",
        "BEGIN x := .5 END.",
        "BEGIN x := ",
    ],
)
def test_invalid_expressions(bad_source):
    with pytest.raises(SyntaxError_):
        eval_code(bad_source)


def test_example_2_arithmetic():
    source = (
        "BEGIN\n"
        "    x := 2 + 3 * (2 + 3);\n"
        "    y := 2 / 2 - 2 + 3 * ((1 + 1) + (1 + 1));\n"
        "END."
    )
    result = eval_code(source)
    assert result == {"x": 17, "y": 11.0}
    assert type(result["x"]) is int
    assert type(result["y"]) is float


def test_example_3_nested_block():
    source = (
        "BEGIN\n"
        "    y := 2;\n"
        "    BEGIN\n"
        "        a := 3;\n"
        "        a := a;\n"
        "        b := 10 + a + 10 * y / 4;\n"
        "        c := a - b\n"
        "    END;\n"
        "    x := 11;\n"
        "END."
    )
    assert eval_code(source) == {"x": 11, "y": 2}


def test_example_4_unary_and_float_division():
    result = eval_code("BEGIN\n    a := -7 / 2;\n    b := +3 * -2;\nEND.")
    assert result == {"a": -3.5, "b": -6}
    assert type(result["a"]) is float
    assert type(result["b"]) is int


def test_example_5_float_literals():
    source = (
        "BEGIN\n"
        "    a := 1.5;\n"
        "    b := a * 2;\n"
        "    c := 1 / 4;\n"
        "    d := a + 1;\n"
        "    e := 4 / 2\n"
        "END."
    )
    result = eval_code(source)
    assert result == {"a": 1.5, "b": 3.0, "c": 0.25, "d": 2.5, "e": 2.0}
    assert all(type(v) is float for v in result.values())


def test_example_6_outer_scope_mutation():
    source = (
        "BEGIN\n"
        "    x := 1;\n"
        "    BEGIN\n"
        "        x := x + 1;\n"
        "        y := 10\n"
        "    END;\n"
        "    z := x\n"
        "END."
    )
    assert eval_code(source) == {"x": 2, "z": 2}


def test_example_7_undefined_variable():
    with pytest.raises(RuntimeError_) as exc:
        eval_code("BEGIN\n    x := y + 1\nEND.")
    assert str(exc.value) == "2:10: runtime: undefined variable 'y'"


def test_example_8_division_by_zero():
    with pytest.raises(RuntimeError_) as exc:
        eval_code("BEGIN\n    x := 1 / 0\nEND.")
    assert str(exc.value) == "2:12: runtime: division by zero"


def test_division_by_float_zero():
    with pytest.raises(RuntimeError_):
        eval_code("BEGIN x := 5.0 / 0.0 END.")


def test_unknown_ast_node():
    class DummyNode(ASTNode):
        pass

    with pytest.raises(NotImplementedError):
        Interpreter().visit(DummyNode())


def test_cli_success_sorted_json(tmp_path):
    pas_file = tmp_path / "prog.pas"
    pas_file.write_text("BEGIN b := 2; a := 1.0 END.", encoding="utf-8")

    pascal_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proc = subprocess.run(
        [sys.executable, os.path.join(pascal_dir, "main.py"), str(pas_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stdout.strip() == '{"a": 1.0, "b": 2}'
    assert json.loads(proc.stdout) == {"a": 1.0, "b": 2}
    assert proc.stderr == ""


def test_cli_error_exit_code_and_stderr(tmp_path):
    pas_file = tmp_path / "bad.pas"
    pas_file.write_text("BEGIN x := 1 / 0 END.", encoding="utf-8")

    pascal_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    proc = subprocess.run(
        [sys.executable, os.path.join(pascal_dir, "main.py"), str(pas_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert proc.stdout == ""
    assert "runtime: division by zero" in proc.stderr


def test_cli_missing_file_and_bad_args():
    assert main([]) == 1
    assert main(["non_existent_file_12345.pas"]) == 1
