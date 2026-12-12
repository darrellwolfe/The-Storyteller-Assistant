from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from storyteller.tts import PiperTTSError, synthesize_piper_wav


class PiperWorker(QObject):
    completed = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        text: str,
        output_path: Path,
        voice_id: str,
    ):
        super().__init__()
        self.text = text
        self.output_path = output_path
        self.voice_id = voice_id

    def run(self) -> None:
        try:
            path = synthesize_piper_wav(
                self.text,
                self.output_path,
                self.voice_id,
            )
            self.completed.emit(str(path))
        except PiperTTSError as error:
            self.failed.emit(str(error))
