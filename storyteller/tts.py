from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen


PIPER_VOICES = {
    "en_US-joe-medium": {
        "name": "Joe",
        "gender": "Male",
        "language": "English (United States)",
    },
    "en_US-kathleen-medium": {
        "name": "Kathleen",
        "gender": "Female",
        "language": "English (United States)",
    },
    "en_US-amy-medium": {
        "name": "Amy",
        "gender": "Female",
        "language": "English (United States)",
        "optional": True,
    },
    "en_US-bryce-medium": {
        "name": "Bryce",
        "gender": "Male",
        "language": "English (United States)",
        "optional": True,
    },
}
DEFAULT_PIPER_VOICE = "en_US-kathleen-medium"
BUNDLED_PIPER_VOICES = (
    "en_US-joe-medium",
    "en_US-kathleen-medium",
)
PIPER_BASE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


class PiperTTSError(RuntimeError):
    pass


def piper_model_directory() -> Path:
    executable_directory = Path(sys.executable).resolve().parent
    bundled_directory = executable_directory / "tts" / "piper"
    if bundled_directory.is_dir():
        return bundled_directory
    source_directory = Path(__file__).resolve().parent.parent / "tts" / "piper"
    if source_directory.is_dir():
        return source_directory
    local_app_data = Path.home() / "AppData" / "Local"
    if sys.platform == "win32":
        import os

        local_app_data = Path(os.environ.get("LOCALAPPDATA", local_app_data))
    return local_app_data / "StorytellerAssistant" / "tts" / "piper"


def piper_model_paths(voice_id: str = DEFAULT_PIPER_VOICE) -> tuple[Path, Path]:
    if voice_id not in PIPER_VOICES:
        voice_id = DEFAULT_PIPER_VOICE
    directory = piper_model_directory()
    model = directory / f"{voice_id}.onnx"
    config = directory / f"{voice_id}.onnx.json"
    return model, config


def piper_is_installed() -> bool:
    if shutil.which("piper"):
        return True
    try:
        result = subprocess.run(
            [sys.executable, "-m", "piper", "--help"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=10,
        )
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def ensure_piper_model(
    voice_id: str = DEFAULT_PIPER_VOICE,
    progress=None,
    destination_directory: Path | None = None,
) -> tuple[Path, Path]:
    if voice_id not in PIPER_VOICES:
        voice_id = DEFAULT_PIPER_VOICE
    if destination_directory is not None:
        directory = destination_directory
        model = directory / f"{voice_id}.onnx"
        config = directory / f"{voice_id}.onnx.json"
    else:
        model, config = piper_model_paths(voice_id)
    model.parent.mkdir(parents=True, exist_ok=True)
    for path, filename in (
        (model, f"{voice_id}.onnx"),
        (config, f"{voice_id}.onnx.json"),
    ):
        if path.is_file() and path.stat().st_size > 1024:
            continue
        if voice_id.startswith("en_US-"):
            voice_name = voice_id[len("en_US-"): -len("-medium")]
            relative = f"en/en_US/{voice_name}/medium"
        else:
            relative = f"en/en_US/{voice_id}/medium"
        url = f"{PIPER_BASE_URL}/{relative}/{filename}"
        temporary = path.with_suffix(path.suffix + ".download")
        try:
            with urlopen(url, timeout=60) as response:
                with temporary.open("wb") as output:
                    while chunk := response.read(1024 * 1024):
                        output.write(chunk)
            temporary.replace(path)
        except Exception as error:
            temporary.unlink(missing_ok=True)
            raise PiperTTSError(
                f"Could not download the Piper voice model: {error}"
            ) from error
        if progress:
            progress(path.name)
    return model, config


def synthesize_piper_wav(
    text: str,
    output_path: Path,
    voice_id: str = DEFAULT_PIPER_VOICE,
) -> Path:
    if not text.strip():
        raise PiperTTSError("There is no text to read.")
    model, config = ensure_piper_model(voice_id)
    executable = shutil.which("piper")
    command = (
        [executable]
        if executable
        else [sys.executable, "-m", "piper"]
    )
    command.extend(
        [
            "--model",
            str(model),
            "--config",
            str(config),
            "--output_file",
            str(output_path),
        ]
    )
    try:
        subprocess.run(
            command,
            input=text,
            text=True,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", "")
        raise PiperTTSError(
            f"Piper could not synthesize the text. {detail or error}"
        ) from error
    if not output_path.is_file():
        raise PiperTTSError("Piper did not create an audio file.")
    return output_path
