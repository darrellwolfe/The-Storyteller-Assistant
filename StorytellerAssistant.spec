# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files


root = Path(SPECPATH)
datas = collect_data_files("storyteller.wiki")
datas += [
    (str(root / "LICENSE"), "."),
    (str(root / "AI_SETUP_GUIDE.md"), "."),
    (
        str(root / "storyteller" / "assets" / "TheStorytellerAssistant_Logo.png"),
        "storyteller/assets",
    ),
    (
        str(root / "storyteller" / "assets" / "TheStorytellerAssistant_Logo.ico"),
        "storyteller/assets",
    ),
]

a = Analysis(
    [str(root / "storyteller" / "app" / "main.py")],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=["piper", "piper.voice"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="StorytellerAssistant",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    icon=str(
        root / "storyteller" / "assets" / "TheStorytellerAssistant_Logo.ico"
    ),
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="StorytellerAssistant",
)
