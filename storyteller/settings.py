from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any


LOGGER = logging.getLogger("storyteller.settings")
SETTINGS_PATH = Path.home() / ".storyteller" / "settings.json"


def load_settings() -> dict[str, Any]:
    try:
        if not SETTINGS_PATH.is_file():
            return {}
        value = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError) as error:
        LOGGER.warning("Could not load application settings: %s", error)
        return {}


def save_settings(settings: dict[str, Any]) -> bool:
    try:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary = SETTINGS_PATH.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(settings, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary.replace(SETTINGS_PATH)
        return True
    except OSError as error:
        LOGGER.error("Could not save application settings: %s", error)
        return False
