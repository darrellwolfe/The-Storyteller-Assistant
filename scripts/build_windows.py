"""Build the Windows app without reusing OneDrive-locked build directories."""

from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import tempfile

from PyInstaller.__main__ import run


ROOT = Path(__file__).resolve().parent.parent
BUILD_ID = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
LOCAL_ROOT = Path(
    os.environ.get("LOCALAPPDATA", tempfile.gettempdir())
) / "StorytellerAssistant" / "work" / BUILD_ID
DIST_ROOT = ROOT / "dist" / f"build_{BUILD_ID}"

run(
    [
        "--clean",
        "--noconfirm",
        "--distpath",
        str(DIST_ROOT),
        "--workpath",
        str(LOCAL_ROOT),
        str(ROOT / "StorytellerAssistant.spec"),
    ]
)

print(f"\nBuild complete: {DIST_ROOT / 'StorytellerAssistant' / 'StorytellerAssistant.exe'}")
