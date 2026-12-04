import json
import sys
from typing import Sequence

from .errors import InterpreterError
from .interpreter import Interpreter


def main(argv: Sequence[str] | None = None) -> int:
    """Запускает интерпретатор из командной строки"""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("Usage: python main.py <path/to/program.pas>", file=sys.stderr)
        return 1

    filepath = args[0]
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            source = file.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"{filepath}:0:0: error: cannot read file: {exc}", file=sys.stderr)
        return 1

    try:
        result = Interpreter().eval(source)
        output = json.dumps(result, sort_keys=True, allow_nan=False)
    except InterpreterError as exc:
        print(f"{filepath}:{exc}", file=sys.stderr)
        return 1
    except (ValueError, OverflowError, RecursionError) as exc:
        print(f"{filepath}:0:0: runtime: {exc}", file=sys.stderr)
        return 1

    print(output)
    return 0
