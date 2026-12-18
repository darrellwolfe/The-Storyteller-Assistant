import logging
import threading
import time
from pathlib import Path

from storyteller.settings import load_settings, save_settings
from storyteller.watcher.file_watcher import _ProjectEventHandler
from storyteller.logging_config import configure_logging, log_directory_path


def test_watcher_debounces_repeated_events():
    calls = []
    handler = _ProjectEventHandler(lambda: calls.append(time.monotonic()), 0.05)

    for _ in range(5):
        class Event:
            src_path = "Novel/Scenes/Arrival.md"
            dest_path = None

        handler._handle(Event())

    time.sleep(0.12)
    assert len(calls) == 1
    assert handler._timer is None


def test_watcher_ignores_only_storyteller_cache(tmp_path: Path):
    calls = []
    handler = _ProjectEventHandler(lambda: calls.append(True), 0.01)

    class Event:
        src_path = str(tmp_path / ".storyteller" / "cache.sqlite3")

    handler._handle(Event())
    time.sleep(0.05)
    assert calls == []


def test_application_settings_round_trip(tmp_path: Path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr("storyteller.settings.SETTINGS_PATH", path)

    assert save_settings({"ollama_model": "qwen3"})
    assert load_settings() == {"ollama_model": "qwen3"}


def test_logging_uses_a_cross_platform_application_log_directory(tmp_path: Path, monkeypatch):
    log_directory = log_directory_path()

    assert "logs" in str(log_directory)
    assert log_directory.name == "logs"


def test_windows_executable_and_installer_use_branded_icon():
    root = Path(__file__).resolve().parents[1]
    spec = (root / "StorytellerAssistant.spec").read_text(encoding="utf-8")
    installer = (root / "scripts" / "inno_setup.iss").read_text(
        encoding="utf-8"
    )

    assert "TheStorytellerAssistant_Logo.ico" in spec
    assert "icon=str(" in spec
    assert "SetupIconFile=" in installer
    assert (root / "storyteller" / "assets" / "TheStorytellerAssistant_Logo.ico").is_file()


def test_release_workflow_requires_windows_signing():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "release.yml").read_text(
        encoding="utf-8"
    )
    builder = (root / "scripts" / "build_installer.py").read_text(
        encoding="utf-8"
    )

    assert "Require Windows signing certificate" in workflow
    assert "WINDOWS_CERT_BASE64 is required for signed Windows releases." in workflow
    assert "WINDOWS_CERT_PASSWORD is required for signed Windows releases." in workflow
    assert 'os.environ.get("GITHUB_ACTIONS") == "true"' in builder


def test_download_site_uses_release_page_fallbacks():
    root = Path(__file__).resolve().parents[1]
    page = (root / "pages" / "index.html").read_text(encoding="utf-8")
    script = (root / "pages" / "app.js").read_text(encoding="utf-8")

    assert 'id="stable-android"' in page
    assert 'id="stable-windows"' in page
    assert 'id="stable-android"' in page
    assert "darrellwolfe/The-Storyteller-Assistant/releases" in page
    assert 'assetUrl(stable, "The-Storyteller-Assistant-Setup.exe")' in script
    assert 'assetUrl(stable, "Storyteller-Android.apk")' in script
    assert "link.href = url || releasesUrl" in script
    assert "androidBrowserIntent(directUrl)" in script
    assert "Android/i" in script


def test_landing_page_explains_project_ai_and_open_source():
    root = Path(__file__).resolve().parents[1]
    page = (root / "pages" / "index.html").read_text(encoding="utf-8")

    assert "A story operating system for human authors" in page
    assert "Analysis, not authorship" in page
    assert "AGPL-3.0" in page
    assert "Read the README" in page
    assert "View the source code" in page
    assert "Read the AGPL-3.0 license" in page


def test_ai_setup_guide_is_nontechnical_and_keeps_advanced_commands_separate():
    root = Path(__file__).resolve().parents[1]
    guide = (root / "AI_SETUP_GUIDE.md").read_text(encoding="utf-8")

    assert "You do not need to use a terminal or enter commands." in guide
    assert "Open the Ollama app" in guide
    assert "## Advanced Troubleshooting" in guide
    assert "ollama --version" in guide


def test_installer_and_source_include_ai_setup_guide():
    root = Path(__file__).resolve().parents[1]
    spec = (root / "StorytellerAssistant.spec").read_text(encoding="utf-8")
    guide = root / "AI_SETUP_GUIDE.md"

    assert "AI_SETUP_GUIDE.md" in spec
    assert guide.is_file()


def test_installer_build_downloads_default_piper_voices():
    root = Path(__file__).resolve().parents[1]
    build_script = (root / "scripts" / "build_installer.py").read_text(
        encoding="utf-8"
    )

    assert "BUNDLED_PIPER_VOICES" in build_script
    assert "tts" in build_script
    assert "piper" in build_script
