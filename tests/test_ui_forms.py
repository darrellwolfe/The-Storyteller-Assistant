import os
from pathlib import Path
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from storyteller.ai.models import (
    AnalysisFinding,
    AnalysisKind,
    AnalysisResult,
)
from storyteller.engine.story_engine import StoryEngine
from storyteller.ui.main_window import MainWindow
from storyteller.ui.themes import THEMES


def test_editor_fields_adapt_to_selected_entity_type(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "Scene prose"
    scene.metadata.update({"pov": "Sarah", "story_day": 4, "characters": ["Sarah"]})
    engine.save_entity(scene)
    character = engine.create_entity("character", "Sarah")
    location = engine.create_entity("location", "Spokane")
    research = engine.create_entity("research", "Train routes")
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.show()
        application.processEvents()

        assert window.project_navigator.select_path(scene.path)
        assert window.scene_fields.isVisible()
        assert not window.description_fields.isVisible()
        assert window.body_label.text() == "Scene text"

        assert window.project_navigator.select_path(character.path)
        assert not window.scene_fields.isVisible()
        assert window.description_fields.isVisible()
        assert window.body_label.text() == "Biography"

        assert window.project_navigator.select_path(location.path)
        assert window.description_label.text() == "Location description"
        assert window.body_label.text() == "Location notes"

        assert window.project_navigator.select_path(research.path)
        assert window.description_label.text() == "Research summary"
        assert window.body_label.text() == "Research notes"

        assert window.project_navigator.select_path(scene.path)
        window.type_input.setCurrentText("character")
        assert not window.scene_fields.isVisible()
        assert window.body_label.text() == "Biography"
        window.save_current()

        saved = window.engine.parser.parse(project.root / "Characters" / "Arrival.md")
        assert saved.type == "character"
        assert "story_day" not in saved.metadata
        assert saved.body == "Scene prose"
    finally:
        window.close()


def test_context_builder_previews_options_and_copies_explicitly(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    engine.create_entity("character", "Sarah")
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "Sarah stepped from the train."
    scene.metadata["characters"] = ["Sarah"]
    engine.save_entity(scene)
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)
        assert window.editor_tabs.isTabEnabled(3)
        assert "Sarah stepped from the train." in window.context_builder_preview.toPlainText()
        assert "### Sarah (character)" in window.context_builder_preview.toPlainText()

        window.include_related_checkbox.setChecked(False)
        window.include_body_checkbox.setChecked(False)
        preview = window.context_builder_preview.toPlainText()
        assert "### Sarah (character)" not in preview
        assert "Sarah stepped from the train." not in preview

        window.copy_context_button.click()
        assert application.clipboard().text() == preview
        assert "Copied context for 1 item(s)" in window.context_builder_summary.text()
    finally:
        window.close()


def test_ai_analysis_requires_context_review_and_explicit_consent(
    tmp_path: Path,
    monkeypatch,
):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "The train arrived at dawn."
    scene.metadata.update({"story_day": 1, "pov": "Sarah", "characters": ["Sarah"]})
    engine.save_entity(scene)
    engine.close()

    class FakeProvider:
        display_name = "Fake local provider"

        def __init__(self):
            self.request = None

        def analyze(self, request):
            self.request = request
            return AnalysisResult(
                kind=request.kind,
                findings=(
                    AnalysisFinding(
                        topic="Timeline",
                        observation="The notes may need review.",
                        evidence="Arrival.md: story_day 1",
                        question="Is this scene in the intended order?",
                    ),
                ),
            )

    provider = FakeProvider()
    monkeypatch.setattr(
        "storyteller.ui.main_window.OllamaProvider",
        lambda _model: provider,
    )
    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.editor_tabs.isTabEnabled(4)
        assert not window.run_analysis_button.isEnabled()
        assert not window.analysis_consent_checkbox.isChecked()

        window.analysis_scope_input.setCurrentIndex(1)
        window.prepare_analysis_button.click()
        application.processEvents()

        assert "The train arrived at dawn." in window.analysis_context_preview.toPlainText()
        assert "nothing has been sent" in window.analysis_context_summary.text()
        assert not window.run_analysis_button.isEnabled()

        window.analysis_consent_checkbox.setChecked(True)
        assert window.run_analysis_button.isEnabled()
        window.run_analysis_button.click()

        deadline = time.monotonic() + 5
        while window.analysis_worker is not None and time.monotonic() < deadline:
            application.processEvents()
            time.sleep(0.01)
        application.processEvents()

        assert provider.request is not None
        assert provider.request.kind == AnalysisKind.CONTINUITY
        assert "The train arrived at dawn." in provider.request.context
        assert "Finding 1: Timeline" in window.analysis_findings_preview.toPlainText()
        assert not window.analysis_consent_checkbox.isChecked()
        window.analysis_kind_input.setCurrentIndex(1)
        assert not window.analysis_findings_preview.toPlainText()
    finally:
        window.close()


def test_editor_autosaves_after_typing_stops(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Autosave")
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)
        window.body_editor.setPlainText("This text should autosave.")
        window.autosave_timer.setInterval(20)
        window.autosave_timer.start()

        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            application.processEvents()
            time.sleep(0.01)
            saved = window.engine.parser.parse(scene.path)
            if saved.body == "This text should autosave.":
                break

        assert window.engine.parser.parse(scene.path).body == "This text should autosave."
        assert not window.editor_dirty
        assert window.save_status_label.text() == "Saved"
    finally:
        window.close()


def test_external_markdown_change_reloads_when_editor_is_clean(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "External")
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)
        external = window.engine.parser.parse(scene.path)
        external.body = "Changed outside the app"
        window.engine.parser.save(external)
        window.refresh_project()
        application.processEvents()

        assert window.body_editor.toPlainText() == "Changed outside the app"
        assert not window.editor_dirty
    finally:
        window.close()


def test_theme_selector_applies_and_persists_builtin_themes(monkeypatch):
    application = QApplication.instance() or QApplication([])
    settings = {"theme": "Light", "ollama_model": "llama3.2"}
    monkeypatch.setattr(
        "storyteller.ui.main_window.load_settings",
        lambda: dict(settings),
    )
    monkeypatch.setattr(
        "storyteller.ui.main_window.save_settings",
        lambda value: settings.update(value) or True,
    )

    window = MainWindow()
    try:
        assert tuple(THEMES) == ("Light", "Dark", "Sepia")
        assert window.theme_input.count() == 3

        for theme_name in THEMES:
            window.theme_input.setCurrentText(theme_name)
            application.processEvents()
            assert settings["theme"] == theme_name
        assert window.theme_input.currentText() == "Sepia"
    finally:
        window.close()
