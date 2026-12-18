"""Build the Windows EXE and create an Inno Setup installer."""

from __future__ import annotations

import base64
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from storyteller.tts import BUNDLED_PIPER_VOICES, ensure_piper_model

from storyteller import __version__

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "dist" / "installer"
ISCC = Path(
    shutil.which("ISCC.exe")
    or str(
        Path.home()
        / "AppData"
        / "Local"
        / "Programs"
        / "Inno Setup 6"
        / "ISCC.exe"
    )
)


def sign_file(path: Path, certificate: Path, password: str) -> None:
    signtool = shutil.which("signtool.exe")
    if signtool is None:
        candidates = sorted(
            (
                Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))
                / "Windows Kits"
                / "10"
                / "bin"
            ).glob("*/x64/signtool.exe"),
            reverse=True,
        )
        signtool = str(candidates[0]) if candidates else None
    if signtool is None:
        raise SystemExit("signtool.exe was not found for Windows code signing.")
    subprocess.run(
        [
            signtool,
            "sign",
            "/f",
            str(certificate),
            "/p",
            password,
            "/fd",
            "SHA256",
            "/tr",
            "http://timestamp.digicert.com",
            "/td",
            "SHA256",
            str(path),
        ],
        check=True,
    )


build_result = subprocess.run(
    [
        "python",
        str(ROOT / "scripts" / "build_windows.py"),
    ],
    check=False,
)
if build_result.returncode != 0:
    raise SystemExit(build_result.returncode)

build_directories = sorted(
    (ROOT / "dist").glob("build_*"),
    key=lambda path: path.stat().st_mtime,
    reverse=True,
)
if not build_directories:
    raise SystemExit("PyInstaller did not create a dist/build_* directory.")

SOURCE_DIR = build_directories[0] / "StorytellerAssistant"
if not SOURCE_DIR.is_dir():
    raise SystemExit(f"PyInstaller output was not found: {SOURCE_DIR}")

voice_directory = SOURCE_DIR / "tts" / "piper"
for voice_id in BUNDLED_PIPER_VOICES:
    print(f"Downloading bundled Piper voice: {voice_id}", flush=True)
    ensure_piper_model(
        voice_id,
        destination_directory=voice_directory,
    )
if not ISCC.is_file():
    raise SystemExit(
        "Inno Setup compiler was not found. Install Inno Setup and retry."
    )

certificate_base64 = os.environ.get("WINDOWS_CERT_BASE64", "").strip()
certificate_path: Path | None = None
certificate_password = os.environ.get("WINDOWS_CERT_PASSWORD", "").strip()
if os.environ.get("GITHUB_ACTIONS") == "true" and not certificate_base64:
    raise SystemExit(
        "WINDOWS_CERT_BASE64 is required for signed Windows releases."
    )
if os.environ.get("GITHUB_ACTIONS") == "true" and not certificate_password:
    raise SystemExit(
        "WINDOWS_CERT_PASSWORD is required for signed Windows releases."
    )
if certificate_base64:
    if not certificate_password:
        raise SystemExit("WINDOWS_CERT_PASSWORD is required for code signing.")
    with tempfile.NamedTemporaryFile(suffix=".pfx", delete=False) as certificate_file:
        certificate_file.write(base64.b64decode(certificate_base64))
        certificate_path = Path(certificate_file.name)
    sign_file(
        SOURCE_DIR / "StorytellerAssistant.exe",
        certificate_path,
        certificate_password,
    )

try:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            str(ISCC),
            f"/dSourceDir={SOURCE_DIR}",
            f"/dOutputDir={OUTPUT_DIR}",
            f"/dAppVersion={__version__}",
            str(ROOT / "scripts" / "inno_setup.iss"),
        ],
        check=False,
    )
    if result.returncode != 0:
        raise SystemExit(result.returncode)
    installer_path = OUTPUT_DIR / (
        f"The-Storyteller-Assistant-Setup-{__version__}.exe"
    )
    if certificate_path is not None:
        sign_file(
            installer_path,
            certificate_path,
            certificate_password,
        )
finally:
    if certificate_path is not None:
        certificate_path.unlink(missing_ok=True)

print(
    f"Installer build complete: "
    f"{OUTPUT_DIR / f'The-Storyteller-Assistant-Setup-{__version__}.exe'}"
)
