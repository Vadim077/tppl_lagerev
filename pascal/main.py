import os
import sys

# Добавляем папку pascal в путь поиска модулей
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from interpreter.cli import main


if __name__ == "__main__":
    sys.exit(main())
