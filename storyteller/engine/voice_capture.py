from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import shutil
from typing import TYPE_CHECKING
from urllib.parse import quote
import uuid
import wave

from storyteller.models.project import StoryEntity

if TYPE_CHECKING:
    from storyteller.engine.story_engine import StoryEngine


LOGGER = logging.getLogger("storyteller.engine.voice_capture")


class VoiceCaptureError(RuntimeError):
    pass


def _project_directory(project_root: Path, directory_name: str | Path) -> Path:
    directory = (project_root / directory_name).resolve()
    try:
        directory.relative_to(project_root)
    except ValueError as error:
        raise VoiceCaptureError(
            f"Project directory must stay inside the project: {directory_name}"
        ) from error
    return directory


def transcribe_wav(audio_path: Path, model_path: Path) -> str:
    if not audio_path.is_file():
        raise VoiceCaptureError(f"Recording not found: {audio_path}")
    if not model_path.is_dir():
        raise VoiceCaptureError(f"Local speech model folder not found: {model_path}")

    try:
        with wave.open(str(audio_path), "rb") as recording:
            if recording.getcomptype() != "NONE":
                raise VoiceCaptureError("The recording must use uncompressed PCM audio.")
            if recording.getnchannels() != 1 or recording.getsampwidth() != 2:
                raise VoiceCaptureError(
                    "The recording must be mono, 16-bit PCM audio."
                )
            sample_rate = recording.getframerate()
            if sample_rate <= 0 or recording.getnframes() == 0:
                raise VoiceCaptureError("The recording contains no audio.")

            try:
                try:
                    import vosk
                except (ImportError, OSError) as error:
                    raise VoiceCaptureError(
                        'Local transcription requires the optional voice extra. '
                        'Install it with: python -m pip install -e ".[voice]"'
                    ) from error
                model = vosk.Model(str(model_path))
                recognizer = vosk.KaldiRecognizer(model, sample_rate)
                recognized_segments: list[str] = []
                while audio_chunk := recording.readframes(4000):
                    if recognizer.AcceptWaveform(audio_chunk):
                        segment = json.loads(recognizer.Result()).get("text", "")
                        if segment:
                            recognized_segments.append(str(segment))
                final_segment = json.loads(recognizer.FinalResult()).get("text", "")
                if final_segment:
                    recognized_segments.append(str(final_segment))
            except Exception as error:
                LOGGER.exception("Vosk could not transcribe recording %s", audio_path)
                raise VoiceCaptureError(f"Local transcription failed: {error}") from error
    except (OSError, RuntimeError, ValueError, wave.Error) as error:
        if isinstance(error, VoiceCaptureError):
            raise
        raise VoiceCaptureError(f"Local transcription failed: {error}") from error

    return " ".join(recognized_segments)


def save_voice_capture(
    engine: StoryEngine,
    audio_path: Path,
    title: str,
    transcript: str,
) -> StoryEntity:
    if not audio_path.is_file():
        raise VoiceCaptureError(f"Recording not found: {audio_path}")
    if not title.strip():
        raise ValueError("Enter a title for the voice note.")

    project_root = engine.project.root.resolve()
    assets_directory = next(
        (
            name
            for name, entity_type in engine.project.directories.items()
            if isinstance(entity_type, str)
            and entity_type.strip().casefold().rstrip("s") == "asset"
        ),
        "Assets",
    )
    inbox_directory = next(
        (
            name
            for name, entity_type in engine.project.directories.items()
            if isinstance(entity_type, str)
            and entity_type.strip().casefold().rstrip("s") == "inbox"
        ),
        "Inbox",
    )
    audio_directory = _project_directory(
        project_root, Path(assets_directory) / "Voice Notes"
    )
    _project_directory(project_root, inbox_directory)
    audio_directory.mkdir(parents=True, exist_ok=True)
    audio_name = f"voice-note-{uuid.uuid4().hex}.wav"
    saved_audio_path = audio_directory / audio_name
    note: StoryEntity | None = None
    completed = False

    try:
        shutil.copy2(audio_path, saved_audio_path)
        note = engine.create_entity("inbox", title.strip(), directory=inbox_directory)
        relative_audio_path = Path(
            os.path.relpath(saved_audio_path, note.path.parent)
        ).as_posix()
        transcript_text = transcript.strip()
        note.body = (
            f"{transcript_text}\n\n" if transcript_text else ""
        ) + f"Audio recording: [Open audio file]({quote(relative_audio_path, safe='/._-')})"
        note.metadata["audio_file"] = saved_audio_path.relative_to(
            project_root
        ).as_posix()
        note.metadata["source"] = "voice_capture"
        engine.save_entity(note)
        completed = True
        return note
    finally:
        if not completed:
            for path in (note.path if note else None, saved_audio_path):
                if path is None:
                    continue
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    LOGGER.exception("Could not clean up incomplete voice note file %s", path)
