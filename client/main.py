"""Запуск десктопного клиента: py -3.13 client/main.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from client.main_window import run_client  # noqa: E402

if __name__ == "__main__":
    run_client()
