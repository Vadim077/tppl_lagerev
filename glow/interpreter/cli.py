import argparse
import sys
from typing import Sequence

from .device import SerialDevice
from .errors import GlowError, SemanticError
from .interpreter import Interpreter


def build_arg_parser() -> argparse.ArgumentParser:
    """Настраивает аргументы запуска"""
    parser = argparse.ArgumentParser(description="Интерпретатор DSL Glow")
    parser.add_argument("file", help="Путь к файлу программы (.glow)")
    parser.add_argument(
        "--port",
        default=None,
        help="Последовательный порт устройства (например, /dev/pts/13). Без флага — режим симуляции",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Точка входа CLI"""
    arg_parser = build_arg_parser()
    try:
        args = arg_parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1

    filepath = args.file
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            source = file.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"{filepath}:0:0: error: cannot read file: {exc}", file=sys.stderr)
        return 1

    try:
        if args.port is not None:
            with SerialDevice(port=args.port) as device:
                result = Interpreter(device=device).run(source)
            print(f"Отправлено кадров: {len(result.frames)}")
        else:
            result = Interpreter().run(source)
            for line in result.trace:
                print(line)
            print(f"Время завершения программы: {result.total_ms} ms")
    except SemanticError as exc:
        print(exc.format_messages(), file=sys.stderr)
        return 1
    except GlowError as exc:
        print(f"{filepath}:{exc}", file=sys.stderr)
        return 1

    return 0
