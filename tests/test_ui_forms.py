import os
from pathlib import Path
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QProcess, Qt
from PySide6.QtGui import QImage, QKeyEvent, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QInputDialog,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
)

from storyteller.ai.models import (
    AnalysisFinding,
    AnalysisKind,
    AnalysisResult,
)
from storyteller.engine.story_engine import StoryEngine
from storyteller.branding import APP_ICON_PATH, APP_LOGO_PATH
from storyteller.updater import ReleaseInfo
from storyteller.ui.main_window import MainWindow
from storyteller.ui.themes import THEMES


def test_dropped_media_imports_into_project(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    source = tmp_path / "dropped.png"
    image = QImage(20, 20, QImage.Format.Format_RGB32)
    image.fill(0x224488)
    assert image.save(str(source))

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.show()
        window.import_dropped_media(str(source))
        application.processEvents()

        imported = project.root / "Assets" / "Image" / "dropped.png"
        assert imported.is_file()
        assert window.media_preview_scroll.isVisible()
    finally:
        window.close()


def test_media_file_selects_in_app_preview(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    image_path = project.root / "Assets" / "Image" / "test.png"
    image_path.parent.mkdir(parents=True)
    image = QImage(32, 24, QImage.Format.Format_RGB32)
    image.fill(0x336699)
    assert image.save(str(image_path))
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.show()
        assert window.project_navigator.select_path(image_path)
        assert not window.media_preview_label.pixmap().isNull()
        application.processEvents()

        assert window.media_preview_scroll.isVisible()
        assert window.body_editor.isHidden()
        assert window.metadata_row_widget.isHidden()
        assert window.save_editor_button.isHidden()
        assert window.body_label.isHidden()
        assert not window.media_preview_label.pixmap().isNull()
        assert window.current_entity is None
    finally:
        window.close()


def test_escape_and_stop_cancel_read_aloud():
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        stopped = []

        class FakePlayer:
            def stop(self):
                stopped.append(True)

        window.piper_player = FakePlayer()
        window.stop_read_aloud_button.setEnabled(True)
        window.read_aloud_status.setText("Reading.")

        window.stop_read_aloud()
        assert stopped
        assert not window.stop_read_aloud_button.isEnabled()
        assert window.read_aloud_status.text() == ""

        window.piper_cancel_requested = False
        window.stop_read_aloud_button.setEnabled(True)
        event = QKeyEvent(
            QEvent.Type.KeyPress,
            Qt.Key.Key_Escape,
            Qt.KeyboardModifier.NoModifier,
        )
        window.keyPressEvent(event)
        assert window.piper_cancel_requested
        assert not window.stop_read_aloud_button.isEnabled()
    finally:
        window.close()


def test_clicking_scenes_folder_shows_streaming_scene_text(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    first = engine.create_entity("scene", "First Scene")
    first.metadata.update({"story_day": 1, "scene_order": 1})
    first.body = "First scene text."
    engine.save_entity(first)
    second = engine.create_entity("scene", "Second Scene")
    second.metadata.update({"story_day": 2, "scene_order": 1})
    second.body = "Second scene text."
    engine.save_entity(second)

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.show()
        window.select_entity(project.root / "Scenes")
        window._handle_multi_select([])
        application.processEvents()

        text = window.body_editor.toPlainText()
        assert window.body_editor.isReadOnly()
        assert window.body_label.text() == "Reading folder: Scenes"
        assert "First Scene" in text
        assert "First scene text." in text
        assert "Second Scene" in text
        assert "Second scene text." in text
        assert "━━━━━━━━" in text
        assert text.index("First Scene") < text.index("Second Scene")
        assert window.read_aloud_widget.isVisible()

        class FakeSpeech:
            def __init__(self):
                self.spoken = ""
                self.stopped = False

            def stop(self):
                self.stopped = True

            def say(self, text):
                self.spoken = text

        speech = FakeSpeech()
        window.text_to_speech = speech
        window.read_aloud_engine_input.setCurrentIndex(
            window.read_aloud_engine_input.findData("windows")
        )
        window.start_read_aloud()
        assert speech.spoken == text
        assert window.read_aloud_status.text() == "Read Aloud may take a moment to start..."
        assert window.stop_read_aloud_button.isEnabled()
        window.stop_read_aloud()
        assert speech.stopped
    finally:
        window.close()


def test_read_aloud_area_has_prominent_focus_mode_button():
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        assert window.focus_mode_button.text() == "Enter Focus Mode"
        assert window.focus_mode_button.minimumHeight() >= 44
        assert window.focus_mode_button.property("accent") is True
    finally:
        window.close()


def test_create_folder_always_creates_at_project_root(tmp_path: Path, monkeypatch):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    engine.create_entity("scene", "Arrival")
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.project_navigator.select_path(project.root / "Scenes" / "Arrival.md")
        monkeypatch.setattr(
            QInputDialog,
            "getText",
            lambda *_args, **_kwargs: ("Worldbuilding", True),
        )

        window.create_folder()
        application.processEvents()

        assert (project.root / "Worldbuilding").is_dir()
        assert not (project.root / "Scenes" / "Worldbuilding").exists()
    finally:
        window.close()


def test_refresh_metadata_controls_preserves_scene_type(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.project_navigator.select_path(scene.path)
        window.type_input.setCurrentText("scene")
        window.refresh_metadata_controls()
        assert window.type_input.currentText() == "scene"
    finally:
        window.close()


def test_editor_fields_adapt_to_selected_entity_type(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "Scene prose"
    scene.metadata.update(
        {
            "pov": "Sarah",
            "story_day": 4.5,
            "scene_order": 2,
            "time_of_day": "14:30",
            "characters": ["Sarah"],
        }
    )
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
        assert window.current_entity is not None
        assert window.current_entity.title == "Arrival"
        assert window.body_editor.toPlainText() == "Scene prose"
        assert window.story_day_input.text() == "4.5"
        assert window.scene_order_input.text() == "2"
        assert window.time_of_day_input.text() == "14:30"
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
        assert "scene_order" not in saved.metadata
        assert "time_of_day" not in saved.metadata
        assert saved.body == "Scene prose"
    finally:
        window.close()


def test_character_dashboard_tab_opens_with_scene_selected(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    sarah = engine.create_entity("character", "Sarah")
    david = engine.create_entity("character", "David")
    scene = engine.create_entity("scene", "Arrival")
    engine.save_entity(scene)
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)
        window.show()
        application.processEvents()

        assert window.editor_tabs.isTabEnabled(1)
        QTest.mouseClick(
            window.editor_tabs.tabBar(),
            Qt.MouseButton.LeftButton,
            pos=window.editor_tabs.tabBar().tabRect(1).center(),
        )
        application.processEvents()

        assert window.editor_tabs.currentIndex() == 1
        assert window.character_dashboard_selector.count() == 2
        assert {
            window.character_dashboard_selector.itemText(index)
            for index in range(window.character_dashboard_selector.count())
        } == {"Sarah", "David"}

        david_index = window.character_dashboard_selector.findText("David")
        window.character_dashboard_selector.setCurrentIndex(david_index)
        assert window.character_dashboard_title.text() == david.title
        assert window.character_dashboard_title.text() != sarah.title
    finally:
        window.close()


def test_scene_dropdown_checks_survive_metadata_refresh(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    sarah = engine.create_entity("character", "Sarah")
    engine.save_entity(sarah)
    harbor = engine.create_entity("location", "Harbor")
    engine.save_entity(harbor)
    market = project.root / "Locations" / "Dawn Harbor" / "Market Square.md"
    market.parent.mkdir(parents=True)
    market.write_text("A crowded market.\n", encoding="utf-8")
    scene = engine.create_entity("scene", "Arrival")
    scene.metadata.update(
        {
            "characters": ["Sarah"],
            "locations": ["Harbor"],
        }
    )
    engine.save_entity(scene)
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)

        window.refresh_metadata_controls()

        assert window.characters_input.selected_values() == ["Sarah"]
        assert window.locations_input.selected_values() == ["Harbor"]
        assert window.characters_input.lineEdit().text() == "Sarah"
        assert window.locations_input.lineEdit().text() == "Harbor"
        assert "Market Square" in [
            window.locations_input.model().item(index).text()
            for index in range(window.locations_input.model().rowCount())
        ]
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
        instances = []

        @staticmethod
        def list_installed_models():
            return ("llama3.2", "qwen2.5:7b")

        def __init__(self, model):
            self.model = model
            self.request = None
            self.__class__.instances.append(self)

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

    monkeypatch.setattr(
        "storyteller.ui.main_window.OllamaProvider",
        FakeProvider,
    )
    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)
        assert window.editor_tabs.isTabEnabled(3)
        confirmed_text = []
        monkeypatch.setattr(
            window,
            "confirm_ai_review",
            lambda: confirmed_text.append(window.prepared_analysis_context) or True,
        )

        assert window.run_analysis_button.isEnabled()
        window.run_analysis_button.click()

        deadline = time.monotonic() + 5
        while window.analysis_worker is not None and time.monotonic() < deadline:
            application.processEvents()
            time.sleep(0.01)
        application.processEvents()

        assert confirmed_text
        assert "The train arrived at dawn." in confirmed_text[0]
        provider = FakeProvider.instances[-1]
        assert provider.request is not None
        assert provider.request.kind == AnalysisKind.CONTINUITY
        assert "The train arrived at dawn." in provider.request.context
        assert "Finding 1: Timeline" in window.analysis_findings_preview.toPlainText()
        assert not window.analysis_approved
        window.analysis_kind_input.setCurrentIndex(1)
        assert not window.analysis_findings_preview.toPlainText()
    finally:
        window.close()


def test_ai_analysis_uses_simple_review_cards_and_setup(monkeypatch):
    application = QApplication.instance() or QApplication([])
    monkeypatch.setattr(
        "storyteller.ui.main_window.load_settings",
        lambda: {"ollama_model": "missing-model"},
    )
    monkeypatch.setattr(
        "storyteller.ui.main_window.save_settings",
        lambda value: True,
    )
    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.OllamaProvider.list_installed_models",
        lambda: ("llama3.2", "qwen2.5:7b"),
    )
    window = MainWindow()
    try:
        assert "Context Builder" not in [
            window.editor_tabs.tabText(index)
            for index in range(window.editor_tabs.count())
        ]
        assert window.analysis_preset_group.button(0).text().startswith(
            "Quick Check"
        )
        assert (
            window.analysis_preset_group.button(1).text()
            .startswith("Character Review")
        )
        assert window.run_analysis_button.text() == "Start Review"
        assert not hasattr(window, "analysis_context_preview")
        assert not hasattr(window, "analysis_consent_checkbox")
        window.editor_tabs.setTabEnabled(3, True)
        window.editor_tabs.setCurrentIndex(3)
        window.show()
        application.processEvents()

        window.analysis_model_input.setCurrentText("missing-model")
        window.check_ollama_setup()
        application.processEvents()

        assert window.analysis_model_input.currentText() == "llama3.2"
        assert window.analysis_model_input.count() == 2
        assert "Ollama found 2 installed model(s)" in window.analysis_status.text()
        assert window.analysis_status.property("status") == "warning"

        window.analysis_preset_group.button(1).click()
        assert window.analysis_kind_input.currentIndex() == 1
        assert window.analysis_scope_input.currentIndex() == 0
        window.analysis_preset_group.button(3).click()
        assert window.analysis_kind_input.currentIndex() == 0
        assert window.analysis_scope_input.currentIndex() == 1
    finally:
        window.close()


def test_start_review_explains_when_no_item_is_selected(
    tmp_path: Path,
    monkeypatch,
):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    engine.create_entity("scene", "Arrival")
    engine.close()
    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.OllamaProvider.list_installed_models",
        lambda: ("qwen2.5:7b",),
    )

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.editor_tabs.setCurrentIndex(3)
        assert window.current_entity is None
        assert window.run_analysis_button.isEnabled()

        window.run_analysis_button.click()
        application.processEvents()

        assert "Select a scene or another item" in window.analysis_status.text()
    finally:
        window.close()


def test_relationship_explorer_tab_opens_without_editor_selection(
    tmp_path: Path,
):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")
    scene = engine.create_entity("scene", "Arrival")
    scene.metadata["characters"] = ["Sarah"]
    engine.save_entity(scene)
    engine.create_entity("research", "Historical Notes")
    engine.create_entity("note", "Loose Thought")
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.show()
        application.processEvents()
        assert window.current_entity is None
        assert window.editor_tabs.isTabEnabled(2)

        QTest.mouseClick(
            window.editor_tabs.tabBar(),
            Qt.MouseButton.LeftButton,
            pos=window.editor_tabs.tabBar().tabRect(2).center(),
        )
        application.processEvents()

        assert window.editor_tabs.currentIndex() == 2
        assert window.relationship_explorer_selector.count() == 2
        scene_index = next(
            index
            for index in range(window.relationship_explorer_selector.count())
            if window.relationship_explorer_selector.itemData(index)
            == str(scene.path)
        )
        window.relationship_explorer_selector.setCurrentIndex(scene_index)
        assert window.relationship_explorer_title.text() == "Relationships for Arrival"
        assert window.relationship_explorer_table.rowCount() == 1
    finally:
        window.close()


def test_timeline_offers_visual_and_table_views_with_clickable_cards(
    tmp_path: Path,
):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")
    location = engine.create_entity("location", "Spokane")
    later = engine.create_entity("scene", "Later")
    later.metadata.update(
        {
            "story_day": 8,
            "pov": "Sarah",
            "characters": ["Sarah"],
            "locations": ["Spokane"],
        }
    )
    engine.save_entity(later)
    earlier = engine.create_entity("scene", "Earlier")
    earlier.metadata.update(
        {
            "story_day": 2,
            "pov": "Sarah",
            "characters": ["Sarah"],
            "locations": ["Spokane"],
        }
    )
    engine.save_entity(earlier)
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        window.show()
        window.editor_tabs.setCurrentIndex(9)
        application.processEvents()

        assert window.timeline_views.currentIndex() == 0
        assert window.timeline_graphic.card_count == 2
        assert window.timeline_graphic.card_paths == (
            str(earlier.path),
            str(later.path),
        )
        assert window.timeline_table.rowCount() == 2

        point = window.timeline_graphic.mapFromScene(
            window.timeline_graphic.card_center(0)
        )
        QTest.mouseClick(
            window.timeline_graphic.viewport(),
            Qt.MouseButton.LeftButton,
            pos=point,
        )
        application.processEvents()
        assert window.current_entity is not None
        assert window.current_entity.path == earlier.path

        window.timeline_table_button.click()
        assert window.timeline_views.currentIndex() == 1
        window.timeline_graphic_button.click()
        assert window.timeline_views.currentIndex() == 0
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


def test_focus_mode_reuses_editor_and_restores_it(tmp_path: Path, monkeypatch):
    application = QApplication.instance() or QApplication([])
    settings = {
        "editor_font_family": "Georgia",
        "editor_font_size": 15,
        "focus_mode_width": 61,
        "focus_mode_font_size": 20,
        "focus_mode_position": "Right",
        "focus_mode_opacity": 64,
    }
    monkeypatch.setattr(
        "storyteller.ui.main_window.load_settings",
        lambda: dict(settings),
    )
    monkeypatch.setattr(
        "storyteller.ui.main_window.save_settings",
        lambda value: settings.update(value) or True,
    )
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Focus")
    scene.body = "The same editor, without the surrounding interface."
    engine.save_entity(scene)
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)
        window.show()
        application.processEvents()
        original_parent = window.body_editor.parent()
        original_index = window.editor_panel_layout.indexOf(window.body_editor)
        window.body_editor.selectAll()
        selected_text = window.body_editor.textCursor().selectedText()

        window.enter_focus_mode()
        application.processEvents()

        assert window.focus_overlay.isVisible()
        assert window.body_editor.parentWidget() is window.focus_overlay.paper
        assert window.read_aloud_widget.parentWidget() is window.focus_overlay.read_aloud_slot
        assert window.focus_mode_button.text() == "Exit Focus Mode"
        assert window.body_editor.toPlainText() == scene.body
        assert window.body_editor.textCursor().selectedText() == selected_text
        assert window.focus_overlay.width_slider.value() == 61
        assert window.focus_overlay.font_size_input.value() == 20
        assert window.focus_overlay.position_input.currentText() == "Right"
        assert window.focus_overlay.opacity_slider.value() == 64
        assert window.body_editor.font().pointSize() == 20
        assert window.focus_mode_action.shortcut().toString() == "F11"

        window.body_editor.setPlainText("Edited while focused.")
        assert window.editor_dirty
        assert window.autosave_timer.isActive()

        window.exit_focus_mode()
        application.processEvents()

        assert not window.focus_overlay.isVisible()
        assert window.body_editor.parentWidget() is original_parent
        assert window.read_aloud_widget.parentWidget() is original_parent
        assert window.focus_mode_button.text() == "Enter Focus Mode"
        assert window.editor_panel_layout.indexOf(window.body_editor) == original_index
        assert window.body_editor.toPlainText() == "Edited while focused."
        assert window.body_editor.font().pointSize() == 15
    finally:
        window.close()


def test_keyboard_shortcuts_and_alt_mnemonics_are_available(monkeypatch):
    application = QApplication.instance() or QApplication([])
    help_messages = []
    monkeypatch.setattr(
        "storyteller.ui.main_window.load_settings",
        lambda: {},
    )
    monkeypatch.setattr(
        "storyteller.ui.main_window.save_settings",
        lambda value: True,
    )
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda _parent, title, text: help_messages.append((title, text)),
    )
    window = MainWindow()
    try:
        window.show()
        application.processEvents()

        assert window.new_item_action.shortcut().toString() == "Ctrl+N"
        assert window.new_folder_action.shortcut().toString() == "Ctrl+Shift+N"
        assert window.create_project_action.shortcut().toString() == "Ctrl+Shift+P"
        assert window.open_project_action.shortcut().toString() == "Ctrl+O"
        assert window.save_action.shortcut().toString() == "Ctrl+S"
        assert window.close_project_action.shortcut().toString() == "Ctrl+F4"
        assert window.project_search_action.shortcut().toString() == "Ctrl+F"
        assert window.spelling_action.shortcut().toString() == "F7"
        assert window.focus_mode_action.shortcut().toString() == "F11"

        menu_titles = [action.text() for action in window.menuBar().actions()]
        assert "&Project" in menu_titles
        assert "&View" in menu_titles
        assert "&Help" in menu_titles
        assert "&Item" in window.new_item_action.text()
        assert "&Folder" in window.new_folder_action.text()

        window.project_search_action.trigger()
        assert window.search_input.hasFocus()
        window.next_tab_action.trigger()
        assert window.editor_tabs.currentIndex() == 7
        window.previous_tab_action.trigger()
        assert window.editor_tabs.currentIndex() == 0

        window.show_keyboard_shortcuts()
        assert help_messages
        assert "Ctrl+N          New item" in help_messages[-1][1]
        assert "Ctrl+click      Toggle item selection" in help_messages[-1][1]
        assert "Shift+click     Select a range of items" in help_messages[-1][1]
        assert "Ctrl+Shift+click  Extend selection by range" in help_messages[-1][1]
        assert "Alt+P" in help_messages[-1][1]
    finally:
        window.close()


def test_story_coach_confirmation_hides_raw_context_and_accepts_question(monkeypatch):
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.prepared_analysis_context = (
        "# Story context\n\n"
        "### Chapter One (scene)\n"
        "characters: []\n"
        "last_edited_at: secret-looking metadata\n"
        "Content:\nStory prose."
    )
    window.analysis_context_summary.setText(
        "Ready to review Chapter One and linked items."
    )
    window.analysis_model_input.setCurrentText("qwen2.5:7b")

    def accepted_exec(dialog):
        editors = dialog.findChildren(QPlainTextEdit)
        assert len(editors) == 1
        editors[0].setPlainText(
            "Did the arrival happen before dawn?"
        )
        assert "story_day" not in dialog.windowTitle()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(QDialog, "exec", accepted_exec)
    try:
        assert window.confirm_ai_review()
        assert window.analysis_user_question == (
            "Did the arrival happen before dawn?"
        )
        assert not hasattr(window, "_raw_context_preview")
    finally:
        window.close()


def test_automatic_update_completion_shows_top_toolbar_button(monkeypatch):
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window.show()
        window.update_check_automatic = True
        release = ReleaseInfo(
            version="99.0.0",
            name="Storyteller 99",
            notes="Release notes",
            page_url="https://example.invalid/release",
            installer_url="https://example.invalid/setup.exe",
            checksums_url="https://example.invalid/SHA256SUMS.txt",
            is_prerelease=False,
        )

        monkeypatch.setattr(
            QMessageBox,
            "question",
            lambda *_args, **_kwargs: QMessageBox.StandardButton.No,
        )
        window._update_check_completed(release)
        application.processEvents()

        assert window.pending_update is release
        assert window.update_available_button.isVisible()
        assert window.update_available_button.text() == "Update Available"

        window._show_pending_update()
    finally:
        window.close()


def test_failed_verified_installer_launch_does_not_close_window(monkeypatch, tmp_path):
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    installer = tmp_path / "The-Storyteller-Assistant-Setup.exe"
    installer.write_bytes(b"test")
    window.pending_update = ReleaseInfo(
        version="99.0.0",
        name="Storyteller 99",
        notes="Release notes",
        page_url="https://example.invalid/release",
        installer_url="https://example.invalid/setup.exe",
        checksums_url="https://example.invalid/SHA256SUMS.txt",
        is_prerelease=False,
    )
    try:
        monkeypatch.setattr(
            QProcess,
            "startDetached",
            lambda *_args, **_kwargs: (False, 0),
        )
        monkeypatch.setattr(
            "storyteller.ui.main_window.QDesktopServices.openUrl",
            lambda *_args, **_kwargs: False,
        )
        closed = []
        monkeypatch.setattr(window, "close", lambda: closed.append(True) or True)
        messages = []
        monkeypatch.setattr(
            QMessageBox,
            "critical",
            lambda *_args: messages.append(_args),
        )

        assert not window._start_verified_installer(installer)
        assert closed == []
        assert len(messages) == 1
        assert "Windows blocked the installer" in messages[0][1]
        assert "application has not been closed" in messages[0][2]
    finally:
        window.close()


def test_focus_mode_controls_persist_and_escape_exits(tmp_path: Path, monkeypatch):
    application = QApplication.instance() or QApplication([])
    settings = {}
    monkeypatch.setattr(
        "storyteller.ui.main_window.load_settings",
        lambda: dict(settings),
    )
    monkeypatch.setattr(
        "storyteller.ui.main_window.save_settings",
        lambda value: settings.update(value) or True,
    )
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Controls")
    engine.save_entity(scene)
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.project_navigator.select_path(scene.path)
        window.show()
        window.focus_mode_action.trigger()
        application.processEvents()
        assert window.focus_overlay.isVisible()

        window.focus_overlay.width_slider.setValue(48)
        window.focus_overlay.font_size_input.setValue(22)
        window.focus_overlay.position_input.setCurrentText("Left")
        window.focus_overlay.opacity_slider.setValue(57)

        assert settings["focus_mode_width"] == 48
        assert settings["focus_mode_font_size"] == 22
        assert settings["focus_mode_position"] == "Left"
        assert settings["focus_mode_opacity"] == 57
        assert window.body_editor.font().pointSize() == 22

        escape = QKeyEvent(
            QEvent.Type.KeyPress,
            Qt.Key.Key_Escape,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(window.focus_overlay, escape)
        assert not window.focus_overlay.isVisible()

        window.focus_mode_action.trigger()
        window.focus_overlay.exit_button.click()
        assert not window.focus_overlay.isVisible()
    finally:
        window.close()


def test_focus_mode_rejects_no_selected_item(monkeypatch):
    application = QApplication.instance() or QApplication([])
    messages = []
    monkeypatch.setattr(
        "storyteller.ui.main_window.load_settings",
        lambda: {},
    )
    monkeypatch.setattr(
        "storyteller.ui.main_window.save_settings",
        lambda value: True,
    )
    monkeypatch.setattr(
        QMessageBox,
        "information",
        lambda *_args, **_kwargs: messages.append(True),
    )
    window = MainWindow()
    try:
        window.enter_focus_mode()
        assert not window.focus_overlay.isVisible()
        assert messages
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
    settings = {"ollama_model": "llama3.2"}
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
        assert tuple(THEMES) == ("Dark", "Light", "Sepia")
        assert window.theme_input.currentText() == "Dark"
        assert window.theme_input.count() == 3
        assert window.theme_input.font().pointSize() >= 14
        assert window.theme_input.view().font().pointSize() >= 14
        assert window.theme_input.minimumWidth() >= 160
        assert window.theme_input.minimumHeight() >= 42

        window.theme_input.setCurrentText("Light")
        for theme_name in THEMES:
            window.theme_input.setCurrentText(theme_name)
            application.processEvents()
            assert settings["theme"] == theme_name
            assert window.theme_input.font().pointSize() >= 14
            assert window.theme_input.view().font().pointSize() >= 14
            if theme_name == "Dark":
                assert (
                    application.palette()
                    .color(QPalette.ColorRole.Window)
                    .name()
                    == "#121826"
                )
                assert (
                    application.palette()
                    .color(QPalette.ColorRole.Base)
                    .name()
                    == "#1a2233"
                )
                assert (
                    application.palette()
                    .color(QPalette.ColorRole.Highlight)
                    .alpha()
                    == 56
                )
                assert (
                    application.palette()
                    .color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text)
                    .name()
                    == "#7e8795"
                )
            elif theme_name == "Light":
                assert (
                    application.palette()
                    .color(QPalette.ColorRole.Window)
                    .name()
                    == "#faf7f0"
                )
                assert (
                    application.palette()
                    .color(QPalette.ColorRole.Base)
                    .name()
                    == "#ffffff"
                )
                assert (
                    application.palette()
                    .color(QPalette.ColorRole.Highlight)
                    .alpha()
                    == 56
                )
                assert (
                    application.palette()
                    .color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text)
                    .name()
                    == "#6b7280"
                )
        assert window.theme_input.currentText() == "Sepia"
    finally:
        window.close()


def test_review_mode_navigates_scenes_and_autosaves_separate_notes(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    later_scene = engine.create_entity("scene", "Later")
    later_scene.body = "Second scene text."
    later_scene.metadata["story_day"] = 2
    engine.save_entity(later_scene)
    earlier_scene = engine.create_entity("scene", "Earlier")
    earlier_scene.body = "First scene text."
    earlier_scene.metadata["story_day"] = 1
    engine.save_entity(earlier_scene)
    engine.close()

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        assert window.editor_tabs.isTabEnabled(4)
        assert window.review_scene_selector.count() == 2
        assert window.review_scene_selector.currentData() == str(earlier_scene.path)
        assert window.review_scene_text.toPlainText() == "First scene text."
        assert window.review_scene_text.isReadOnly()
        assert window.review_scene_warnings.text().startswith("Warnings:")

        window.review_notes_editor.setPlainText("Check the opening's pacing.")
        window.review_autosave_timer.setInterval(20)
        window.review_autosave_timer.start()

        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            application.processEvents()
            time.sleep(0.01)
            notes = window.engine.review_notes_for(
                next(item for item in window.engine.entities if item.path == earlier_scene.path)
            )
            if notes.text == "Check the opening's pacing.":
                break

        saved_scene = window.engine.parser.parse(earlier_scene.path)
        notes = window.engine.review_notes_for(saved_scene)
        assert notes.text == "Check the opening's pacing."
        assert saved_scene.body == "First scene text."
        assert window.review_scene_selector.currentData() == str(earlier_scene.path)

        window.review_next_button.click()
        application.processEvents()
        assert window.review_scene_selector.currentData() == str(later_scene.path)
        assert window.review_scene_text.toPlainText() == "Second scene text."
        assert window.review_notes_editor.toPlainText() == ""
    finally:
        window.close()


def test_close_project_saves_pending_edits_and_keeps_application_open(
    tmp_path: Path,
):
    application = QApplication.instance() or QApplication([])
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "The train arrived."
    engine.save_entity(scene)
    engine.close()

    window = MainWindow()
    try:
        assert not window.close_project_action.isEnabled()
        window.open_project_instance(project.root)
        window.show()
        application.processEvents()
        assert window.close_project_action.isEnabled()
        assert window.project_navigator.project_root == project.root

        assert window.project_navigator.select_path(scene.path)
        window.title_input.setText("Arrival Revised")
        window.review_notes_editor.setPlainText("Check the arrival timeline.")
        assert window.editor_dirty
        assert window.review_notes_dirty
        window.close_project_action.trigger()
        application.processEvents()

        assert window.isVisible()
        assert window.engine is None
        assert window.watcher is None
        assert not window.close_project_action.isEnabled()
        assert window.project_label.text() == "No project open"
        assert window.project_navigator.project_root is None
        assert window.project_navigator.topLevelItemCount() == 0
        assert window.timeline_table.rowCount() == 0
        assert not window.editor_tabs.isTabEnabled(3)
        assert not window.editor_tabs.isTabEnabled(4)

        saved = StoryEngine.open_project(project.root)
        reopened_engine = StoryEngine(saved)
        reopened_engine.reindex()
        reopened_scene = next(
            (
                entity for entity in reopened_engine.entities
                if entity.title == "Arrival Revised"
            ),
            None,
        )
        assert reopened_scene is not None, [
            (entity.title, entity.path) for entity in reopened_engine.entities
        ]
        assert reopened_scene.body == "The train arrived."
        assert (
            reopened_engine.review_notes_for(reopened_scene).text
            == "Check the arrival timeline."
        )
        reopened_engine.close()

        window.open_project_instance(project.root)
        assert window.engine is not None
        assert window.close_project_action.isEnabled()
    finally:
        window.close()


def test_recent_projects_persist_and_open_without_duplicates(
    tmp_path: Path,
    monkeypatch,
):
    application = QApplication.instance() or QApplication([])
    settings = {}
    monkeypatch.setattr(
        "storyteller.ui.main_window.load_settings",
        lambda: dict(settings),
    )
    monkeypatch.setattr(
        "storyteller.ui.main_window.save_settings",
        lambda value: settings.update(value) or True,
    )
    first_project = StoryEngine.create_project(tmp_path / "First Novel")
    second_project = StoryEngine.create_project(tmp_path / "Second Novel")

    window = MainWindow()
    try:
        window.open_project_instance(first_project.root, remember_recent=True)
        window.close_project()
        window.open_project_instance(second_project.root, remember_recent=True)

        assert settings["recent_projects"] == [
            str(second_project.root),
            str(first_project.root),
        ]
        recent_actions = window.recent_projects_menu.actions()
        assert len(recent_actions) == 2
        assert recent_actions[0].data() == str(second_project.root)
        assert recent_actions[1].data() == str(first_project.root)

        settings["recent_projects"].append(str(tmp_path / "Unavailable"))
        window.app_settings = dict(settings)
        window.refresh_recent_projects()
        assert len(window.recent_projects_menu.actions()) == 2

        window.close_project()
        window.recent_projects_menu.actions()[1].trigger()
        assert window.engine is not None
        assert window.engine.project.root == first_project.root
        assert settings["recent_projects"] == [
            str(first_project.root),
            str(second_project.root),
        ]
    finally:
        window.close()


def test_project_and_help_menus_keep_theme_in_toolbar():
    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        menus = {
            action.text().replace("&", ""): action.menu()
            for action in window.menuBar().actions()
        }
        project_menu = menus["Project"]
        help_menu = menus["Help"]
        assert isinstance(project_menu, QMenu)
        assert isinstance(help_menu, QMenu)
        project_actions = {
            action.text().replace("&", "") for action in project_menu.actions()
        }
        assert {
            "Create Project...",
            "Open Project...",
            "Recent Projects",
            "Close Project",
            "New Folder...",
            "New Item...",
        } <= project_actions
        assert not any("StoryQL" in action for action in project_actions)
        help_actions = {
            action.text().replace("&", "") for action in help_menu.actions()
        }
        assert {
            "How to Use...",
            "Check for Updates...",
            "Update Channel...",
            "Send Feedback...",
            "About...",
        } <= help_actions
        assert window.theme_input.count() == 3
    finally:
        window.close()


def test_placeholder_logo_is_used_in_window_and_about_dialog(monkeypatch):
    QApplication.instance() or QApplication([])
    window = MainWindow()
    about_details = {}

    def capture_about(dialog):
        about_details["icon"] = dialog.iconPixmap()
        about_details["text"] = dialog.text()
        return QMessageBox.StandardButton.Ok

    monkeypatch.setattr(QMessageBox, "exec", capture_about)
    try:
        assert APP_LOGO_PATH.is_file()
        assert APP_ICON_PATH.is_file()
        assert not window.windowIcon().isNull()

        window.show_about()

        assert not about_details["icon"].isNull()
        assert "placeholder artwork" in about_details["text"]
    finally:
        window.close()
