import logging
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from storyteller.engine.voice_capture import VoiceCaptureError, transcribe_wav


LOGGER = logging.getLogger("storyteller.ui.voice_transcription_worker")


class VoiceTranscriptionWorker(QObject):
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, audio_path: Path, model_path: Path):
        super().__init__()
        self.audio_path = audio_path
        self.model_path = model_path

    def run(self) -> None:
        try:
            transcript = transcribe_wav(self.audio_path, self.model_path)
        except VoiceCaptureError as error:
            self.failed.emit(str(error))
            return
        except Exception as error:
            LOGGER.exception("Unexpected local transcription error")
            self.failed.emit(f"Transcription could not be completed: {error}")
            return
        self.completed.emit(transcript)
