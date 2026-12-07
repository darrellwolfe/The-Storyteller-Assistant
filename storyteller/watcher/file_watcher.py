from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import threading

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer


class _ProjectEventHandler(FileSystemEventHandler):
    def __init__(self, callback: Callable[[], None], debounce_seconds: float = 0.35):
        super().__init__()
        self.callback = callback
        self.debounce_seconds = debounce_seconds
        self._timer: threading.Timer | None = None
        self._lock = threading.Lock()

    def on_created(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def on_modified(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def on_deleted(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def on_moved(self, event: FileSystemEvent) -> None:
        self._handle(event)

    def _handle(self, event: FileSystemEvent) -> None:
        paths = [Path(event.src_path)]
        destination = getattr(event, "dest_path", None)
        if destination:
            paths.append(Path(destination))
        if any(".storyteller" in path.parts for path in paths):
            return

        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
            self._timer = threading.Timer(
                self.debounce_seconds,
                self._emit,
            )
            self._timer.daemon = True
            self._timer.start()

    def _emit(self) -> None:
        with self._lock:
            self._timer = None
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
        if self.handler._timer is not None:
            self.handler._timer.cancel()
            self.handler._timer = None
        if self.observer.is_alive():
            self.observer.stop()
            self.observer.join(timeout=5)
