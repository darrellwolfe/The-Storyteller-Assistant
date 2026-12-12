from pathlib import Path

from storyteller.tts import (
    DEFAULT_PIPER_VOICE,
    PIPER_VOICES,
    BUNDLED_PIPER_VOICES,
    PiperTTSError,
    piper_model_paths,
    synthesize_piper_wav,
)


def test_piper_default_models_are_local_and_versioned():
    model, config = piper_model_paths(DEFAULT_PIPER_VOICE)
    assert DEFAULT_PIPER_VOICE == "en_US-kathleen-medium"
    assert PIPER_VOICES["en_US-joe-medium"]["gender"] == "Male"
    assert PIPER_VOICES["en_US-kathleen-medium"]["gender"] == "Female"
    assert PIPER_VOICES["en_US-amy-medium"]["optional"] is True
    assert PIPER_VOICES["en_US-bryce-medium"]["optional"] is True
    assert set(BUNDLED_PIPER_VOICES) == {
        "en_US-joe-medium",
        "en_US-kathleen-medium",
    }
    assert model.name == f"{DEFAULT_PIPER_VOICE}.onnx"
    assert config.name == f"{DEFAULT_PIPER_VOICE}.onnx.json"
    assert "StorytellerAssistant" in str(model)


def test_piper_rejects_empty_text(tmp_path: Path):
    try:
        synthesize_piper_wav("  ", tmp_path / "empty.wav")
    except PiperTTSError as error:
        assert "no text" in str(error).casefold()
    else:
        raise AssertionError("Empty Piper text was accepted")
