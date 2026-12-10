from pathlib import Path
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from storyteller.ui.main_window import MainWindow
from storyteller.engine.story_engine import StoryEngine

from storyteller.engine.spelling import (
    add_personal_word,
    add_project_word,
    check_spelling,
    load_dictionary,
    project_dictionary_path,
)


def test_spelling_finds_typo_and_suggests_correction():
    issues = check_spelling("The train arrved at dawn.")

    arrved = next((issue for issue in issues if issue.word == "arrved"), None)
    assert arrved is not None
    assert arrved.count == 1
    assert "arrived" in arrved.suggestions


def test_project_dictionary_suppresses_custom_word(tmp_path: Path):
    add_project_word(tmp_path, "velarion")
    issues_before = check_spelling("Velarion stood near the gate.", tmp_path)
    assert all(issue.word != "velarion" for issue in issues_before)

    path = project_dictionary_path(tmp_path)
    assert "velarion" in load_dictionary(path)


def test_live_spelling_underlines_misspelled_text(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.project_navigator.select_path(scene.path)
        window.body_editor.setPlainText("The train arrved at dawn.")
        window.refresh_live_spelling()
        if window.live_spelling_thread is not None:
            window.live_spelling_thread.join(timeout=5)
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            application.processEvents()
            if window.body_editor.extraSelections():
                break
            time.sleep(0.01)

        selections = window.body_editor.extraSelections()
        assert len(selections) >= 1
        assert selections[0].cursor.selectedText() == "arrved"
    finally:
        window.close()
