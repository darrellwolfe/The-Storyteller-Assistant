from __future__ import annotations

import sys
import ctypes

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from storyteller import __version__
from storyteller.branding import APP_LOGO_PATH, APP_USER_MODEL_ID
from storyteller.logging_config import configure_logging
from storyteller.ui.main_window import MainWindow


def main() -> int:
    configure_logging()
    app_mutex = None
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            APP_USER_MODEL_ID
        )
        app_mutex = ctypes.windll.kernel32.CreateMutexW(
            None, False, APP_USER_MODEL_ID
        )
    app = QApplication(sys.argv)
    app.setApplicationName("The Storyteller Assistant")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(APP_LOGO_PATH)))
    window = MainWindow()
    window.show()
    result = app.exec()
    if app_mutex:
        ctypes.windll.kernel32.CloseHandle(app_mutex)
    return result


if __name__ == "__main__":
    raise SystemExit(main())

