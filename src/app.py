from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from src.engine.engine import TradingEngine
from src.gui.main_window import MainWindow
from src.storage.repository import Repository


def main() -> int:
    app = QApplication(sys.argv)
    repo = Repository()
    repo.ensure_default_settings()
    engine = TradingEngine(repo)
    w = MainWindow(repo, engine)
    w.resize(1000, 650)
    w.show()
    engine.start()
    code = app.exec()
    engine.stop()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
