import json
import os
from pathlib import Path
import sys
import types
from urllib.parse import unquote
import wave

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtMultimedia import QAudio, QAudioFormat, QAudioSource, QMediaDevices
from PySide6.QtWidgets import QApplication

from storyteller.engine.story_engine import StoryEngine
from storyteller.engine.voice_capture import (
    VoiceCaptureError,
    save_voice_capture,
    transcribe_wav,
)
from storyteller.ui.main_window import MainWindow, _voice_audio_error_present
from storyteller.ui.voice_transcription_worker import VoiceTranscriptionWorker


def _write_wav(
    path: Path,
    *,
    channels: int = 1,
    sample_width: int = 2,
    frame_count: int = 8000,
    sample_rate: int = 16000,
) -> None:
    with wave.open(str(path), "wb") as recording:
        recording.setnchannels(channels)
        recording.setsampwidth(sample_width)
        recording.setframerate(sample_rate)
        recording.writeframes(b"\0" * frame_count * channels * sample_width)


def test_transcribe_wav_uses_local_model_and_combines_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    audio_path = tmp_path / "capture.wav"
    model_path = tmp_path / "model"
    model_path.mkdir()
    _write_wav(audio_path)
    observed_rates: list[int] = []

    class FakeRecognizer:
        def __init__(self, _model, sample_rate: int):
            observed_rates.append(sample_rate)
            self.chunk_count = 0

        def AcceptWaveform(self, _chunk: bytes) -> bool:
            self.chunk_count += 1
            return True

        def Result(self) -> str:
            return json.dumps({"text": f"segment {self.chunk_count}"})

        def FinalResult(self) -> str:
            return json.dumps({"text": "finished"})

    monkeypatch.setitem(
        sys.modules,
        "vosk",
        types.SimpleNamespace(Model=lambda _path: object(), KaldiRecognizer=FakeRecognizer),
    )

    assert transcribe_wav(audio_path, model_path) == "segment 1 segment 2 finished"
    assert observed_rates == [16000]


def test_transcribe_wav_rejects_non_mono_audio(tmp_path: Path):
    audio_path = tmp_path / "stereo.wav"
    model_path = tmp_path / "model"
    model_path.mkdir()
    _write_wav(audio_path, channels=2)

    with pytest.raises(VoiceCaptureError, match="mono, 16-bit PCM"):
        transcribe_wav(audio_path, model_path)


def test_vosk_exceptions_are_reported_as_transcription_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    audio_path = tmp_path / "capture.wav"
    model_path = tmp_path / "model"
    model_path.mkdir()
    _write_wav(audio_path)

    def fail_model(_path: str):
        raise Exception("model files are invalid")

    monkeypatch.setitem(
        sys.modules,
        "vosk",
        types.SimpleNamespace(Model=fail_model, KaldiRecognizer=None),
    )

    with pytest.raises(VoiceCaptureError, match="model files are invalid"):
        transcribe_wav(audio_path, model_path)


def test_missing_optional_vosk_dependency_has_install_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    audio_path = tmp_path / "capture.wav"
    model_path = tmp_path / "model"
    model_path.mkdir()
    _write_wav(audio_path)
    monkeypatch.setitem(sys.modules, "vosk", None)

    with pytest.raises(VoiceCaptureError, match=r"python -m pip install -e"):
        transcribe_wav(audio_path, model_path)


def test_transcription_worker_emits_actionable_failure():
    worker = VoiceTranscriptionWorker(Path("missing.wav"), Path("missing-model"))
    failures: list[str] = []
    worker.failed.connect(failures.append)

    worker.run()

    assert failures == ["Recording not found: missing.wav"]


def test_qt_no_error_value_allows_microphone_start():
    audio_format = QAudioFormat()
    audio_format.setSampleRate(16000)
    audio_format.setChannelCount(1)
    audio_format.setSampleFormat(QAudioFormat.SampleFormat.Int16)
    source = QAudioSource(QMediaDevices.defaultAudioInput(), audio_format)

    assert source.error().name == "NoError"
    assert not _voice_audio_error_present(source.error())
    assert _voice_audio_error_present(QAudio.Error.OpenError)


def test_save_voice_capture_creates_linked_audio_and_inbox_note(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    audio_path = tmp_path / "capture.wav"
    _write_wav(audio_path)

    try:
        note = save_voice_capture(
            engine,
            audio_path,
            "Voice idea",
            "A character remembers the old lighthouse.",
        )
        saved_note = engine.parser.parse(note.path)

        saved_audio = project.root / saved_note.metadata["audio_file"]
        audio_link = unquote(saved_note.body.rsplit("](", 1)[1].removesuffix(")"))
        assert note.path.parent == project.root / "Inbox"
        assert saved_note.body.startswith(
            "A character remembers the old lighthouse.\n\n"
        )
        assert (note.path.parent / audio_link).resolve() == saved_audio.resolve()
        assert saved_audio.is_file()
        assert saved_note.metadata["source"] == "voice_capture"
    finally:
        engine.close()


def test_save_voice_capture_rejects_project_directory_escape(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    project.directories = {"../outside": "asset", "Inbox": "inbox"}
    engine = StoryEngine(project)
    audio_path = tmp_path / "capture.wav"
    _write_wav(audio_path)

    try:
        with pytest.raises(VoiceCaptureError, match="must stay inside the project"):
            save_voice_capture(engine, audio_path, "Voice idea", "Transcript")
    finally:
        engine.close()


def test_voice_capture_controls_follow_project_state(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Draft")
    engine.close()
    window = MainWindow()

    try:
        assert not window.editor_tabs.isTabEnabled(6)
        assert not window.voice_record_button.isEnabled()

        window.open_project_instance(project.root)
        application.processEvents()
        assert window.editor_tabs.isTabEnabled(6)
        assert window.voice_record_button.isEnabled()

        assert window.project_navigator.select_path(scene.path)
        assert window.current_entity is not None
        window.body_editor.setPlainText("Unsaved user prose")
        assert window.editor_dirty
        window.autosave_timer.stop()
        window.voice_model_path_input.clear()
        window.voice_audio_path = tmp_path / "pending.wav"
        _write_wav(window.voice_audio_path)
        window.voice_title_input.setText("Voice memo")
        window.update_voice_capture_controls()
        assert not window.voice_transcribe_button.isEnabled()
        assert window.voice_save_button.isEnabled()
        assert window.save_voice_note()
        assert window.editor_dirty
        assert window.body_editor.toPlainText() == "Unsaved user prose"
        assert window.engine.parser.parse(scene.path).body == ""

        window.voice_audio_path = None

        window.close_project()
        application.processEvents()
        assert window.engine is None, (
            window.editor_dirty,
            window.save_status_label.text(),
            window.current_entity.path if window.current_entity else None,
        )
        assert "Unsaved user prose" in scene.path.read_text(encoding="utf-8")
        assert not window.editor_tabs.isTabEnabled(6)
        assert not window.voice_record_button.isEnabled()
    finally:
        window.close()
