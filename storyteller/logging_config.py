from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import platform


def log_directory_path() -> Path:
    if sys.platform == "win32":
        base = Path(
            os.environ.get("LOCALAPPDATA")
            or Path.home() / "AppData" / "Local"
        )
        return base / "The Storyteller Assistant" / "logs"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "The Storyteller Assistant"
    base = Path(
        os.environ.get("XDG_STATE_HOME")
        or Path.home() / ".local" / "state"
    )
    return base / "storyteller-assistant" / "logs"


def configure_logging() -> Path:
    log_directory = log_directory_path()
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

    if sys.platform == "win32":
        legacy_log_directory = Path.home() / ".storyteller" / "logs"
        legacy_log_directory.mkdir(parents=True, exist_ok=True)
        legacy_log_path = legacy_log_directory / "storyteller.log"
        if not any(
            isinstance(handler, RotatingFileHandler)
            and getattr(handler, "baseFilename", "") == str(legacy_log_path)
            for handler in logger.handlers
        ):
            legacy_handler = RotatingFileHandler(
                legacy_log_path,
                maxBytes=2 * 1024 * 1024,
                backupCount=5,
                encoding="utf-8",
            )
            legacy_handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s %(levelname)s %(name)s %(threadName)s %(message)s"
                )
            )
            logger.addHandler(legacy_handler)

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
    logger.info(
        "Storyteller logging initialized: platform=%s python=%s",
        platform.platform(),
        sys.version.replace("\n", " "),
    )
    logger.info("Log file: %s", log_path)
    return log_path


def log_uncaught_thread_exception(
    args: tuple[type[BaseException], BaseException, object] | object,
) -> None:
    if isinstance(args, tuple) and len(args) == 3:
        exception_type, exception, traceback_object = args
    else:
        exception_type = getattr(args, "exc_type", None)
        exception = getattr(args, "exc_value", None)
        traceback_object = getattr(args, "exc_traceback", None)
    logging.getLogger("storyteller").critical(
        "Unhandled thread exception",
        exc_info=(
            exception_type,
            exception,
            traceback_object,
        ),
    )
