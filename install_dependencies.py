"""Install the Storyteller Assistant and its declared dependencies.

Run ``python install_dependencies.py`` from any working directory. Pass
``--test`` for test tools and ``--voice`` for offline transcription support.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="install test dependencies too")
    parser.add_argument("--voice", action="store_true", help="install offline transcription support too")
    args = parser.parse_args()
    extras = [name for name, enabled in (("test", args.test), ("voice", args.voice)) if enabled]
    requirement = f".[{','.join(extras)}]" if extras else "."
    command = [sys.executable, "-m", "pip", "install", "-e", requirement]
    print(f"Installing project dependencies from {ROOT}...", flush=True)
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
