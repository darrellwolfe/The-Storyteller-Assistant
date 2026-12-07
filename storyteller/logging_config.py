from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys


def configure_logging() -> Path:
    log_directory = Path.home() / ".storyteller" / "logs"
    log_directory.mkdir(parents=True, exist_ok=True)
    log_path = log_directory / "storyteller.log"

    logger = logging.getLogger("storyteller")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not any(
        isinstance(handler, RotatingFileHandler)
        and getattr(handler, "baseFilename", "") == str(log_path)
        for handler in logger.handlers
    ):
        handler = RotatingFileHandler(
            log_path,
            maxBytes=2 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s %(threadName)s %(message)s"
            )
        )
        logger.addHandler(handler)

    def excepthook(
        exception_type: type[BaseException],
        exception: BaseException,
        traceback,
    ) -> None:
        logger.critical(
            "Unhandled application exception",
            exc_info=(exception_type, exception, traceback),
        )
        sys.__excepthook__(exception_type, exception, traceback)

    sys.excepthook = excepthook
    logger.info("Storyteller logging initialized")
    return log_path
