from __future__ import annotations

import sys
import ctypes

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from storyteller.branding import APP_LOGO_PATH, APP_USER_MODEL_ID
from storyteller.logging_config import configure_logging
from storyteller.ui.main_window import MainWindow


def main() -> int:
    configure_logging()
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            APP_USER_MODEL_ID
        )
    app = QApplication(sys.argv)
    app.setApplicationName("The Storyteller Assistant")
    app.setWindowIcon(QIcon(str(APP_LOGO_PATH)))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

