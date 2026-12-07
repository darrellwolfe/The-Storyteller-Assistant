from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer


class _ProjectEventHandler(FileSystemEventHandler):
    def __init__(self, callback: Callable[[], None]):
        super().__init__()
        self.callback = callback

    def on_created(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def on_modified(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def on_deleted(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def on_moved(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def _handle(self, event: FileSystemEvent) -> None:
        path = Path(event.src_path)
        if path.suffix.lower() in {".md", ".markdown"}:
            self.callback()


class ProjectFileWatcher:
    def __init__(self, project_root: Path, callback: Callable[[], None]):
        self.project_root = project_root
        self.callback = callback
        self.observer = Observer()
        self.handler = _ProjectEventHandler(callback)

    def start(self) -> None:
        self.observer.schedule(self.handler, str(self.project_root), recursive=True)
        self.observer.start()

    def stop(self) -> None:
        if self.observer.is_alive():
            self.observer.stop()
            self.observer.join(timeout=5)
