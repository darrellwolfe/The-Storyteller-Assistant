from __future__ import annotations

import sys
import ctypes
import logging

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from storyteller import __version__
from storyteller.branding import APP_LOGO_PATH, APP_USER_MODEL_ID
from storyteller.logging_config import configure_logging, log_uncaught_thread_exception
from storyteller.ui.main_window import MainWindow


def main() -> int:
    log_path = configure_logging()
    logging.getLogger("storyteller.app").info(
        "Starting The Storyteller Assistant %s",
        __version__,
    )
    import threading

    threading.excepthook = log_uncaught_thread_exception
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
    logging.getLogger("storyteller.app").info(
        "Application exiting with code %s; log=%s",
        result,
        log_path,
    )
    if app_mutex:
        ctypes.windll.kernel32.CloseHandle(app_mutex)
    return result


if __name__ == "__main__":
    raise SystemExit(main())

