"""
Ponto de entrada da aplicação Task Manager (MVC em Python).

Executa:
    python main.py
"""
import sys
import os

# Garante que os pacotes locais sejam encontrados
sys.path.insert(0, os.path.dirname(__file__))

from database.db import initialize_db
from views.console_view import ConsoleView


def main() -> None:
    initialize_db()
    view = ConsoleView()
    try:
        view.run()
    except KeyboardInterrupt:
        print("\n\n  Encerrado pelo usuário.\n")


if __name__ == "__main__":
    main()
