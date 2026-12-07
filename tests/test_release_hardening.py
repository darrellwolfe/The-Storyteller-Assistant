import logging
import threading
import time
from pathlib import Path

from storyteller.settings import load_settings, save_settings
from storyteller.watcher.file_watcher import _ProjectEventHandler


def test_watcher_debounces_repeated_events():
    calls = []
    handler = _ProjectEventHandler(lambda: calls.append(time.monotonic()), 0.05)

    for _ in range(5):
        class Event:
            src_path = "Novel/Scenes/Arrival.md"
            dest_path = None

        handler._handle(Event())

    time.sleep(0.12)
    assert len(calls) == 1
    assert handler._timer is None


def test_watcher_ignores_only_storyteller_cache(tmp_path: Path):
    calls = []
    handler = _ProjectEventHandler(lambda: calls.append(True), 0.01)

    class Event:
        src_path = str(tmp_path / ".storyteller" / "cache.sqlite3")

    handler._handle(Event())
    time.sleep(0.05)
    assert calls == []


def test_application_settings_round_trip(tmp_path: Path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr("storyteller.settings.SETTINGS_PATH", path)

    assert save_settings({"ollama_model": "qwen3"})
    assert load_settings() == {"ollama_model": "qwen3"}
