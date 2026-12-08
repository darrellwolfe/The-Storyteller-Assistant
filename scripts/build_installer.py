"""Build the Windows EXE and create an Inno Setup installer."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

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
if not ISCC.is_file():
    raise SystemExit(
        "Inno Setup compiler was not found. Install Inno Setup and retry."
    )

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
result = subprocess.run(
    [
        str(ISCC),
        f"/dSourceDir={SOURCE_DIR}",
        f"/dOutputDir={OUTPUT_DIR}",
        f"/dAppVersion=0.2.0",
        str(ROOT / "scripts" / "inno_setup.iss"),
    ],
    check=False,
)
if result.returncode != 0:
    raise SystemExit(result.returncode)

print(
    f"Installer build complete: "
    f"{OUTPUT_DIR / 'The-Storyteller-Assistant-Setup-0.2.0.exe'}"
)
