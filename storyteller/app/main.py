from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from storyteller.logging_config import configure_logging
from storyteller.ui.main_window import MainWindow


def main() -> int:
    configure_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("The Storyteller Assistant")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

