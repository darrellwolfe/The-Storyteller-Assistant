from __future__ import annotations

import logging
from pathlib import Path
from threading import Thread

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from storyteller.engine.story_engine import StoryEngine
from storyteller.ai.context import build_project_context
from storyteller.ai.models import (
    AIProviderError,
    AnalysisFinding,
    AnalysisKind,
    AnalysisRequest,
    AnalysisResult,
)
from storyteller.ai.ollama_provider import OllamaProvider
from storyteller.models.project import StoryEntity
from storyteller.settings import load_settings, save_settings
from storyteller.ui.themes import THEMES, apply_theme
from storyteller.ui.analysis_worker import AnalysisWorker
from storyteller.ui.metadata_controls import CheckableComboBox
from storyteller.ui.project_navigator import ProjectNavigator
from storyteller.watcher.file_watcher import ProjectFileWatcher


class ExternalChangeSignal(QObject):
    changed = Signal()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("The Storyteller Assistant")
        self.resize(1100, 700)
        self.logger = logging.getLogger("storyteller.ui")
        self.app_settings = load_settings()

        self.engine: StoryEngine | None = None
        self.watcher: ProjectFileWatcher | None = None
        self.current_entity: StoryEntity | None = None
        self.loaded_entity_signature: bytes | None = None
        self.editor_dirty = False
        self.loading_editor = False
        self.refreshing_project = False
        self._external_conflict_prompted = False
        self.context_builder_item_count = 0
        self.analysis_worker: AnalysisWorker | None = None
        self.analysis_thread: Thread | None = None
        self.prepared_analysis_context: str | None = None
        self.analysis_revision = 0
        self.active_analysis_revision: int | None = None
        self.review_scene: StoryEntity | None = None
        self.review_notes_signature: bytes | None = None
        self.review_notes_dirty = False
        self.loading_review_notes = False
        self.change_signal = ExternalChangeSignal()
        self.change_signal.changed.connect(self.refresh_project)

        self._build_ui()
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setSingleShot(True)
        self.autosave_timer.setInterval(900)
        self.autosave_timer.timeout.connect(self.autosave_current)
        self.review_autosave_timer = QTimer(self)
        self.review_autosave_timer.setSingleShot(True)
        self.review_autosave_timer.setInterval(900)
        self.review_autosave_timer.timeout.connect(self.autosave_review_notes)
        self._connect_autosave_signals()
        saved_model = str(self.app_settings.get("ollama_model", "llama3.2")).strip()
        self.analysis_model_input.setText(saved_model or "llama3.2")
        saved_theme = str(self.app_settings.get("theme", "Light")).strip()
        if saved_theme not in THEMES:
            saved_theme = "Light"
        self.theme_input.setCurrentText(saved_theme)
        apply_theme(saved_theme)

    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QVBoxLayout(root)

        toolbar = QHBoxLayout()
        self.project_label = QLabel("No project open")
        self.save_status_label = QLabel("")
        self.save_status_label.setMinimumWidth(130)
        self.theme_input = QComboBox()
        self.theme_input.addItems(THEMES)
        self.theme_input.setToolTip("Choose the application theme")
        self.theme_input.currentTextChanged.connect(self.change_theme)
        create_button = QPushButton("Create Project")
        open_button = QPushButton("Open Project")
        new_entity_button = QPushButton("New Item")
        new_folder_button = QPushButton("New Folder")
        create_button.clicked.connect(self.create_project)
        open_button.clicked.connect(self.open_project)
        new_entity_button.clicked.connect(self.create_entity_dialog)
        new_folder_button.clicked.connect(self.create_folder)
        toolbar.addWidget(self.project_label)
        toolbar.addStretch()
        toolbar.addWidget(self.save_status_label)
        toolbar.addWidget(QLabel("Theme"))
        toolbar.addWidget(self.theme_input)
        toolbar.addWidget(create_button)
        toolbar.addWidget(open_button)
        toolbar.addWidget(new_folder_button)
        toolbar.addWidget(new_entity_button)
        root_layout.addLayout(toolbar)

        splitter = QSplitter()

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search title, body, or metadata")
        self.search_input.textChanged.connect(self.search)
        self.navigation_tabs = QTabWidget()
        self.project_navigator = ProjectNavigator()
        self.project_navigator.entity_selected.connect(self.select_entity)
        self.project_navigator.move_requested.connect(self.move_entity)
        self.project_navigator.reorder_requested.connect(self.reorder_entities)
        self.navigation_tabs.addTab(self.project_navigator, "Project")

        timeline_widget = QWidget()
        timeline_layout = QVBoxLayout(timeline_widget)
        timeline_layout.setContentsMargins(0, 0, 0, 0)
        self.timeline_warnings = QLabel("Open a project to view its timeline.")
        self.timeline_warnings.setWordWrap(True)
        self.timeline_table = QTableWidget(0, 6)
        self.timeline_table.setHorizontalHeaderLabels(
            ["Day", "Scene", "POV", "Characters", "Locations", "Warnings"]
        )
        self.timeline_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.timeline_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.timeline_table.setSortingEnabled(False)
        self.timeline_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.timeline_table.horizontalHeader().setSectionResizeMode(
            5, QHeaderView.ResizeMode.Stretch
        )
        self.timeline_table.cellClicked.connect(self.open_timeline_row)
        timeline_layout.addWidget(self.timeline_warnings)
        timeline_layout.addWidget(self.timeline_table)
        self.navigation_tabs.addTab(timeline_widget, "Timeline")
        left_layout.addWidget(self.search_input)
        left_layout.addWidget(self.navigation_tabs)

        editor = QWidget()
        editor_layout = QVBoxLayout(editor)
        metadata_layout = QHBoxLayout()

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Title")
        self.type_input = QComboBox()
        self.type_input.setEditable(False)
        self.type_input.addItems(["scene", "character", "location", "plotline", "research", "inbox"])
        self.type_input.currentTextChanged.connect(self.update_editor_for_type)
        self.status_input = QComboBox()
        self.status_input.setEditable(False)
        self.status_input.addItems(["draft", "revision", "final"])
        self.pov_input = QComboBox()
        self.pov_input.setEditable(False)
        self.pov_input.setPlaceholderText("Select point of view")
        self.story_day_input = QLineEdit()
        self.story_day_input.setPlaceholderText("Story day")

        metadata_layout.addWidget(QLabel("Title"))
        metadata_layout.addWidget(self.title_input)
        metadata_layout.addWidget(QLabel("Type"))
        metadata_layout.addWidget(self.type_input)
        metadata_layout.addWidget(QLabel("Status"))
        metadata_layout.addWidget(self.status_input)

        self.characters_input = CheckableComboBox("Select characters")
        self.locations_input = CheckableComboBox("Select locations")
        self.plotlines_input = CheckableComboBox("Select plotlines")
        self.description_input = QLineEdit()
        self.description_label = QLabel("Description")
        self.description_input.setPlaceholderText("Description")

        editor_layout.addLayout(metadata_layout)
        description_layout = QHBoxLayout()
        description_layout.addWidget(self.description_label)
        description_layout.addWidget(self.description_input)
        self.description_fields = QWidget()
        self.description_fields.setLayout(description_layout)
        editor_layout.addWidget(self.description_fields)
        second_row = QHBoxLayout()
        second_row.addWidget(QLabel("POV"))
        second_row.addWidget(self.pov_input)
        second_row.addWidget(QLabel("Story day"))
        second_row.addWidget(self.story_day_input)
        scene_fields_layout = QVBoxLayout()
        scene_fields_layout.addLayout(second_row)
        scene_fields_layout.addWidget(QLabel("Characters"))
        scene_fields_layout.addWidget(self.characters_input)
        scene_fields_layout.addWidget(QLabel("Locations"))
        scene_fields_layout.addWidget(self.locations_input)
        scene_fields_layout.addWidget(QLabel("Plotlines"))
        scene_fields_layout.addWidget(self.plotlines_input)
        self.scene_fields = QWidget()
        self.scene_fields.setLayout(scene_fields_layout)
        editor_layout.addWidget(self.scene_fields)

        self.body_label = QLabel("Content")
        editor_layout.addWidget(self.body_label)
        self.body_editor = QPlainTextEdit()
        editor_layout.addWidget(self.body_editor)
        save_button = QPushButton("Save")
        save_button.clicked.connect(self.save_current)
        editor_layout.addWidget(save_button)

        self.editor_tabs = QTabWidget()
        self.editor_tabs.addTab(editor, "Editor")
        self.character_dashboard_tab = self._build_character_dashboard()
        self.editor_tabs.addTab(self.character_dashboard_tab, "Character Dashboard")
        self.relationship_explorer_tab = self._build_relationship_explorer()
        self.editor_tabs.addTab(self.relationship_explorer_tab, "Relationship Explorer")
        self.context_builder_tab = self._build_context_builder()
        self.editor_tabs.addTab(self.context_builder_tab, "Context Builder")
        self.ai_analysis_tab = self._build_ai_analysis()
        self.editor_tabs.addTab(self.ai_analysis_tab, "AI Analysis")
        self.review_mode_tab = self._build_review_mode()
        self.editor_tabs.addTab(self.review_mode_tab, "Review Mode")
        self.editor_tabs.setTabEnabled(1, False)
        self.editor_tabs.setTabEnabled(2, False)
        self.editor_tabs.setTabEnabled(3, False)
        self.editor_tabs.setTabEnabled(4, False)
        self.editor_tabs.setTabEnabled(5, False)
        self.update_editor_for_type(self.type_input.currentText())

        splitter.addWidget(left)
        splitter.addWidget(self.editor_tabs)
        splitter.setSizes([280, 820])
        root_layout.addWidget(splitter)
        self.setCentralWidget(root)

    def _build_character_dashboard(self) -> QWidget:
        dashboard = QWidget()
        layout = QVBoxLayout(dashboard)
        self.character_dashboard_title = QLabel("Select a character to view their dashboard.")
        self.character_dashboard_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.character_dashboard_description = QLabel()
        self.character_dashboard_description.setWordWrap(True)
        self.character_dashboard_biography = QPlainTextEdit()
        self.character_dashboard_biography.setReadOnly(True)
        self.character_dashboard_biography.setPlaceholderText("No biography written yet.")
        self.character_dashboard_appearances = QLabel()
        self.character_dashboard_locations = QLabel()
        self.character_dashboard_locations.setWordWrap(True)
        self.character_dashboard_plotlines = QLabel()
        self.character_dashboard_plotlines.setWordWrap(True)
        self.character_dashboard_table = QTableWidget(0, 3)
        self.character_dashboard_table.setHorizontalHeaderLabels(["Story day", "Scene", "Role"])
        self.character_dashboard_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.character_dashboard_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.character_dashboard_table.cellDoubleClicked.connect(
            self.open_character_dashboard_scene
        )
        layout.addWidget(self.character_dashboard_title)
        layout.addWidget(QLabel("Description"))
        layout.addWidget(self.character_dashboard_description)
        layout.addWidget(QLabel("Biography"))
        layout.addWidget(self.character_dashboard_biography)
        layout.addWidget(self.character_dashboard_appearances)
        layout.addWidget(self.character_dashboard_table)
        layout.addWidget(QLabel("Locations visited"))
        layout.addWidget(self.character_dashboard_locations)
        layout.addWidget(QLabel("Plotlines"))
        layout.addWidget(self.character_dashboard_plotlines)
        return dashboard

    def _build_relationship_explorer(self) -> QWidget:
        explorer = QWidget()
        layout = QVBoxLayout(explorer)
        self.relationship_explorer_title = QLabel(
            "Select an item to explore its relationships."
        )
        self.relationship_explorer_summary = QLabel()
        self.relationship_explorer_table = QTableWidget(0, 3)
        self.relationship_explorer_table.setHorizontalHeaderLabels(
            ["Type", "Relationship", "Name"]
        )
        self.relationship_explorer_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.relationship_explorer_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )
        self.relationship_explorer_table.cellDoubleClicked.connect(
            self.open_relationship_entity
        )
        layout.addWidget(self.relationship_explorer_title)
        layout.addWidget(self.relationship_explorer_summary)
        layout.addWidget(self.relationship_explorer_table)
        return explorer

    def _build_context_builder(self) -> QWidget:
        builder = QWidget()
        layout = QVBoxLayout(builder)
        self.context_builder_summary = QLabel("Select an item to build context.")
        self.include_related_checkbox = QCheckBox("Include directly related items")
        self.include_related_checkbox.setChecked(True)
        self.include_body_checkbox = QCheckBox("Include Markdown body text")
        self.include_body_checkbox.setChecked(True)
        self.include_related_checkbox.toggled.connect(self.refresh_context_builder)
        self.include_body_checkbox.toggled.connect(self.refresh_context_builder)
        self.context_builder_preview = QPlainTextEdit()
        self.context_builder_preview.setReadOnly(True)
        self.copy_context_button = QPushButton("Copy context")
        self.copy_context_button.clicked.connect(self.copy_context)
        layout.addWidget(self.context_builder_summary)
        layout.addWidget(self.include_related_checkbox)
        layout.addWidget(self.include_body_checkbox)
        layout.addWidget(self.context_builder_preview)
        layout.addWidget(self.copy_context_button)
        return builder

    def _build_ai_analysis(self) -> QWidget:
        analysis = QWidget()
        layout = QVBoxLayout(analysis)
        layout.addWidget(
            QLabel(
                "Local Ollama analysis only. Review and save your Markdown first; "
                "results are advisory and are never saved to story files."
            )
        )

        controls = QHBoxLayout()
        self.analysis_kind_input = QComboBox()
        self.analysis_kind_input.addItem("Continuity", AnalysisKind.CONTINUITY)
        self.analysis_kind_input.addItem(
            "Character consistency", AnalysisKind.CHARACTER_CONSISTENCY
        )
        self.analysis_kind_input.addItem("Plot tracking", AnalysisKind.PLOT_TRACKING)
        self.analysis_scope_input = QComboBox()
        self.analysis_scope_input.addItem(
            "Selected item and direct links", "selected"
        )
        self.analysis_scope_input.addItem("Entire project", "project")
        self.analysis_model_input = QLineEdit("llama3.2")
        self.analysis_model_input.setPlaceholderText("Installed Ollama model name")
        self.analysis_model_input.setToolTip(
            "Enter a model already installed in your local Ollama instance."
        )
        controls.addWidget(QLabel("Analysis"))
        controls.addWidget(self.analysis_kind_input)
        controls.addWidget(QLabel("Scope"))
        controls.addWidget(self.analysis_scope_input)
        controls.addWidget(QLabel("Local model"))
        controls.addWidget(self.analysis_model_input)
        layout.addLayout(controls)

        self.analysis_context_summary = QLabel(
            "Prepare and review context before approving an analysis."
        )
        self.analysis_context_summary.setToolTip(
            "Whole-project context is limited to 100,000 characters."
        )
        self.analysis_context_tabs = QTabWidget()
        self.analysis_context_preview = QPlainTextEdit()
        self.analysis_context_preview.setReadOnly(True)
        self.analysis_findings_preview = QPlainTextEdit()
        self.analysis_findings_preview.setReadOnly(True)
        self.analysis_context_tabs.addTab(self.analysis_context_preview, "Context preview")
        self.analysis_context_tabs.addTab(self.analysis_findings_preview, "Findings")
        layout.addWidget(self.analysis_context_summary)
        layout.addWidget(self.analysis_context_tabs)

        self.analysis_consent_checkbox = QCheckBox(
            "I approve sending this reviewed context to my local Ollama instance."
        )
        self.analysis_consent_checkbox.setChecked(False)
        self.analysis_status = QLabel("No analysis has been run.")
        buttons = QHBoxLayout()
        self.prepare_analysis_button = QPushButton("Prepare context preview")
        self.run_analysis_button = QPushButton("Analyze with local Ollama")
        self.run_analysis_button.setEnabled(False)
        self.cancel_analysis_button = QPushButton("Cancel")
        self.cancel_analysis_button.setEnabled(False)
        self.prepare_analysis_button.clicked.connect(self.prepare_analysis_context)
        self.run_analysis_button.clicked.connect(self.run_ai_analysis)
        self.cancel_analysis_button.clicked.connect(self.cancel_ai_analysis)
        self.analysis_consent_checkbox.toggled.connect(self.update_analysis_controls)
        self.analysis_model_input.textChanged.connect(self.analysis_options_changed)
        self.analysis_scope_input.currentIndexChanged.connect(
            self.invalidate_analysis_preview
        )
        self.analysis_kind_input.currentIndexChanged.connect(
            self.analysis_options_changed
        )
        buttons.addWidget(self.prepare_analysis_button)
        buttons.addWidget(self.run_analysis_button)
        buttons.addWidget(self.cancel_analysis_button)
        layout.addWidget(self.analysis_consent_checkbox)
        layout.addLayout(buttons)
        layout.addWidget(self.analysis_status)
        return analysis

    def _build_review_mode(self) -> QWidget:
        review = QWidget()
        layout = QVBoxLayout(review)
        layout.addWidget(
            QLabel(
                "Review scenes in story-day order. Scene text is read-only here; "
                "your review notes are saved separately from story files."
            )
        )

        navigation = QHBoxLayout()
        self.review_previous_button = QPushButton("Previous Scene")
        self.review_scene_selector = QComboBox()
        self.review_next_button = QPushButton("Next Scene")
        self.review_previous_button.clicked.connect(lambda: self.move_review_scene(-1))
        self.review_next_button.clicked.connect(lambda: self.move_review_scene(1))
        self.review_scene_selector.currentIndexChanged.connect(
            self.select_review_scene
        )
        navigation.addWidget(self.review_previous_button)
        navigation.addWidget(self.review_scene_selector, 1)
        navigation.addWidget(self.review_next_button)
        layout.addLayout(navigation)

        self.review_scene_summary = QLabel("Open a project to review its scenes.")
        self.review_scene_summary.setWordWrap(True)
        self.review_scene_warnings = QLabel("")
        self.review_scene_warnings.setWordWrap(True)
        layout.addWidget(self.review_scene_summary)
        layout.addWidget(self.review_scene_warnings)

        content = QSplitter(Qt.Orientation.Horizontal)
        scene_panel = QWidget()
        scene_layout = QVBoxLayout(scene_panel)
        scene_layout.addWidget(QLabel("Scene text (read-only)"))
        self.review_scene_text = QPlainTextEdit()
        self.review_scene_text.setReadOnly(True)
        scene_layout.addWidget(self.review_scene_text)

        notes_panel = QWidget()
        notes_layout = QVBoxLayout(notes_panel)
        notes_layout.addWidget(QLabel("Review notes (separate file)"))
        self.review_notes_editor = QPlainTextEdit()
        self.review_notes_editor.setPlaceholderText(
            "Capture questions, continuity checks, or revision reminders here."
        )
        self.review_notes_editor.textChanged.connect(self.mark_review_notes_dirty)
        self.review_notes_status = QLabel("")
        notes_layout.addWidget(self.review_notes_editor)
        notes_layout.addWidget(self.review_notes_status)

        content.addWidget(scene_panel)
        content.addWidget(notes_panel)
        content.setSizes([500, 500])
        layout.addWidget(content)
        return review

    def create_project(self) -> None:
        parent = QFileDialog.getExistingDirectory(self, "Choose a parent folder")
        if not parent:
            return
        name, accepted = QFileDialog.getSaveFileName(
            self,
            "Create project folder",
            str(Path(parent) / "MyNovel"),
            "All files (*)",
        )
        if not accepted:
            return
        root = Path(name)
        project = StoryEngine.create_project(root)
        self.open_project_instance(project.root)

    def open_project(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Open Storyteller project")
        if folder:
            self.open_project_instance(Path(folder))

    def open_project_instance(self, root: Path) -> None:
        if self.editor_dirty:
            self.save_current()
            if self.editor_dirty:
                return
        if self.review_notes_dirty and not self.save_review_notes():
            return
        self.review_autosave_timer.stop()
        self.autosave_timer.stop()
        if self.watcher:
            self.watcher.stop()
        if self.engine:
            self.engine.close()
        try:
            project = StoryEngine.open_project(root)
            self.engine = StoryEngine(project)
            self.engine.reindex()
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to open project %s", root)
            QMessageBox.warning(self, "Unable to open project", str(error))
            return
        self.project_label.setText(project.name)
        self.editor_tabs.setTabEnabled(4, True)
        self.editor_tabs.setTabEnabled(5, True)
        self.watcher = ProjectFileWatcher(root, self.change_signal.changed.emit)
        self.watcher.start()
        self.refresh_project()

    def refresh_project(self) -> None:
        if not self.engine:
            return
        if self.refreshing_project:
            return
        self.refreshing_project = True
        try:
            self.engine.reindex()
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to reindex project")
            QMessageBox.warning(self, "Unable to refresh project", str(error))
            self.refreshing_project = False
            return

        if self.current_entity is not None:
            refreshed = next(
                (
                    entity
                    for entity in self.engine.entities
                    if entity.path == self.current_entity.path
                ),
                None,
            )
            if refreshed is None:
                self.current_entity = None
                self.clear_current_editor()
            else:
                self._handle_external_change(refreshed)

        self.refresh_metadata_controls()
        self.display_project(self.search_input.text())
        self.refresh_timeline()
        self.refresh_review_workspace()
        self.invalidate_analysis_preview()
        self.refreshing_project = False

    def refresh_metadata_controls(self) -> None:
        if not self.engine:
            return

        entity_types = self.available_entity_types()
        current_type = self.type_input.currentText()
        self.type_input.clear()
        self.type_input.addItems(entity_types)
        if current_type and current_type not in entity_types:
            self.type_input.addItem(current_type)

        statuses = ["draft", "revision", "final"]
        statuses.extend(
            str(entity.metadata["status"])
            for entity in self.engine.entities
            if entity.metadata.get("status")
            and str(entity.metadata["status"]) not in statuses
        )
        current_status = self.status_input.currentText()
        self.status_input.clear()
        self.status_input.addItems(statuses)
        self.status_input.setCurrentText(current_status if current_status in statuses else "draft")

        characters = self._entity_titles("character")
        pov_values = list(characters)
        pov_values.extend(
            str(entity.metadata["pov"])
            for entity in self.engine.entities
            if entity.metadata.get("pov") and str(entity.metadata["pov"]) not in pov_values
        )
        current_pov = self.pov_input.currentText()
        self.pov_input.clear()
        self.pov_input.addItems(pov_values)
        self.pov_input.setCurrentText(current_pov)

        self.characters_input.set_options(
            [*characters, *self._metadata_values("characters")]
        )
        self.locations_input.set_options(
            [*self._entity_titles("location"), *self._metadata_values("locations")]
        )
        self.plotlines_input.set_options(
            [*self._entity_titles("plotline"), *self._metadata_values("plotlines")]
        )

    def _entity_titles(self, entity_type: str) -> list[str]:
        if not self.engine:
            return []
        return sorted(
            {
                entity.title
                for entity in self.engine.entities
                if entity.type.casefold().rstrip("s") == entity_type
            },
            key=str.casefold,
        )

    def _metadata_values(self, key: str) -> list[str]:
        if not self.engine:
            return []
        values: set[str] = set()
        for entity in self.engine.entities:
            value = entity.metadata.get(key, [])
            if not isinstance(value, list):
                value = [value]
            values.update(str(item).strip() for item in value if str(item).strip())
        return sorted(values, key=str.casefold)

    def available_entity_types(self) -> list[str]:
        if not self.engine:
            return []
        entity_types = list(
            dict.fromkeys(
                entity_type
                for directory, entity_type in self.engine.project.directories.items()
                if directory.casefold() != "assets"
            )
        )
        entity_types.extend(
            entity.type
            for entity in self.engine.entities
            if entity.type not in entity_types
        )
        return entity_types

    def display_project(self, query: str = "") -> None:
        if not self.engine:
            return
        visible_paths = None
        if query.strip():
            visible_paths = {
                (self.engine.project.root / record["path"]).resolve()
                for record in self.engine.search(query)
            }
        self.project_navigator.rebuild(
            self.engine.project.root,
            self.engine.entities,
            visible_paths=visible_paths,
        )

    def refresh_timeline(self) -> None:
        if not self.engine:
            return
        report = self.engine.timeline()
        self.timeline_table.setRowCount(len(report.scenes))
        for row, scene in enumerate(report.scenes):
            entity = scene.entity
            values = (
                scene.display_day,
                entity.title,
                str(entity.metadata.get("pov", "")),
                self._join_metadata(entity, "characters"),
                self._join_metadata(entity, "locations"),
                "; ".join(scene.warnings),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, str(entity.path))
                self.timeline_table.setItem(row, column, item)

        warning_parts = []
        if report.gaps:
            ranges = [
                str(start) if start == end else f"{start}-{end}"
                for start, end in report.gaps
            ]
            warning_parts.append("Gaps in story days: " + ", ".join(ranges))
        scene_warning_count = sum(bool(scene.warnings) for scene in report.scenes)
        if scene_warning_count:
            warning_parts.append(
                f"{scene_warning_count} scene(s) need metadata review; see Warnings column."
            )
        self.timeline_warnings.setText(
            " | ".join(warning_parts) if warning_parts else "No timeline gaps or metadata warnings."
        )

    def refresh_review_workspace(self) -> None:
        if not self.engine:
            return
        report = self.engine.timeline()
        selected_path = (
            self.review_scene.path.resolve() if self.review_scene is not None else None
        )
        self.review_scene_selector.blockSignals(True)
        self.review_scene_selector.clear()
        selected_index = -1
        for scene in report.scenes:
            label = f"Day {scene.display_day} - {scene.entity.title}"
            if scene.warnings:
                label += f" ({len(scene.warnings)} warning(s))"
            self.review_scene_selector.addItem(label, str(scene.entity.path))
            if selected_path == scene.entity.path.resolve():
                selected_index = self.review_scene_selector.count() - 1
        if selected_index < 0 and self.review_scene_selector.count():
            selected_index = 0
        self.review_scene_selector.setCurrentIndex(selected_index)
        self.review_scene_selector.blockSignals(False)

        has_scenes = selected_index >= 0
        self.review_previous_button.setEnabled(has_scenes and selected_index > 0)
        self.review_next_button.setEnabled(
            has_scenes and selected_index < self.review_scene_selector.count() - 1
        )
        if selected_path is not None and selected_index < 0 and self.review_notes_dirty:
            self.review_scene_selector.setCurrentIndex(-1)
            self.review_scene_summary.setText(
                "The reviewed scene moved or was deleted. Save or resolve its notes "
                "before selecting another scene."
            )
            self.review_scene_warnings.setText(
                "Review notes remain attached to the original project path."
            )
            self.review_scene_text.clear()
            return
        if not has_scenes:
            self.review_scene = None
            self.review_scene_summary.setText("This project has no scenes to review.")
            self.review_scene_warnings.clear()
            self.review_scene_text.clear()
            self.loading_review_notes = True
            self.review_notes_editor.clear()
            self.loading_review_notes = False
            self.review_notes_signature = None
            self.review_notes_dirty = False
            self.review_notes_status.clear()
            return

        path = Path(self.review_scene_selector.currentData())
        scene = next((item.entity for item in report.scenes if item.entity.path == path), None)
        if scene is not None:
            self.display_review_scene(scene, reload_notes=not self.review_notes_dirty)

    def display_review_scene(
        self,
        scene: StoryEntity,
        reload_notes: bool = True,
    ) -> None:
        if not self.engine:
            return
        timeline_scene = next(
            (
                item
                for item in self.engine.timeline().scenes
                if item.entity.path == scene.path
            ),
            None,
        )
        if timeline_scene is None:
            return

        self.review_scene = scene
        day = timeline_scene.display_day
        pov = str(scene.metadata.get("pov", "")).strip() or "Not specified"
        characters = self._join_metadata(scene, "characters") or "None listed"
        locations = self._join_metadata(scene, "locations") or "None listed"
        self.review_scene_summary.setText(
            f"{scene.title} | Day {day} | POV: {pov} | "
            f"Characters: {characters} | Locations: {locations}"
        )
        self.review_scene_warnings.setText(
            "Warnings: " + "; ".join(timeline_scene.warnings)
            if timeline_scene.warnings
            else "No timeline metadata warnings."
        )
        self.review_scene_text.setPlainText(scene.body)
        if reload_notes:
            self.loading_review_notes = True
            try:
                review_notes = self.engine.review_notes_for(scene)
                self.review_notes_editor.setPlainText(review_notes.text)
                self.review_notes_signature = self._file_signature(
                    review_notes.notes_path
                )
                self.review_notes_dirty = False
                self.review_notes_status.setText(
                    "Saved separately from the scene." if review_notes.text else ""
                )
            except (OSError, ValueError) as error:
                self.logger.exception("Unable to load review notes for %s", scene.path)
                self.review_notes_status.setText("Could not load review notes.")
                QMessageBox.warning(self, "Unable to load review notes", str(error))
            finally:
                self.loading_review_notes = False

    def select_review_scene(self, index: int) -> None:
        if not self.engine or index < 0:
            return
        if self.review_notes_dirty and not self.save_review_notes():
            self._restore_review_scene_selection()
            return
        path_value = self.review_scene_selector.itemData(index)
        if not path_value:
            return
        scene = next(
            (
                item
                for item in self.engine.timeline().scenes
                if item.entity.path == Path(path_value)
            ),
            None,
        )
        if scene is not None:
            self.display_review_scene(scene.entity)
        self.review_previous_button.setEnabled(index > 0)
        self.review_next_button.setEnabled(
            index < self.review_scene_selector.count() - 1
        )

    def _restore_review_scene_selection(self) -> None:
        if self.review_scene is None:
            return
        self.review_scene_selector.blockSignals(True)
        index = self.review_scene_selector.findData(str(self.review_scene.path))
        if index >= 0:
            self.review_scene_selector.setCurrentIndex(index)
        self.review_scene_selector.blockSignals(False)

    def move_review_scene(self, direction: int) -> None:
        index = self.review_scene_selector.currentIndex()
        target_index = index + direction
        if 0 <= target_index < self.review_scene_selector.count():
            self.review_scene_selector.setCurrentIndex(target_index)

    def mark_review_notes_dirty(self) -> None:
        if self.loading_review_notes or self.review_scene is None:
            return
        self.review_notes_dirty = True
        self.review_notes_status.setText("Unsaved review notes...")
        self.review_autosave_timer.start()

    def autosave_review_notes(self) -> None:
        self.save_review_notes()

    def save_review_notes(self) -> bool:
        if not self.review_notes_dirty:
            return True
        if not self.engine or not self.review_scene:
            return False
        try:
            notes_path = self.engine.review_notes.notes_path_for(self.review_scene)
            current_signature = self._file_signature(notes_path)
            if current_signature != self.review_notes_signature:
                choice = QMessageBox.question(
                    self,
                    "Review notes changed externally",
                    "These review notes changed outside the application. "
                    "Overwrite them with your current notes, reload them, or cancel?",
                    QMessageBox.StandardButton.Save
                    | QMessageBox.StandardButton.Discard
                    | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Cancel,
                )
                if choice == QMessageBox.StandardButton.Discard:
                    self.display_review_scene(self.review_scene)
                    return True
                if choice != QMessageBox.StandardButton.Save:
                    self.review_notes_status.setText(
                        "Conflict: review notes were not overwritten."
                    )
                    return False

            notes = self.engine.save_review_notes(
                self.review_scene,
                self.review_notes_editor.toPlainText(),
            )
            self.review_notes_signature = self._file_signature(notes.notes_path)
            self.review_notes_dirty = False
            self.review_notes_status.setText("Review notes saved separately.")
            self.logger.info("Saved review notes for %s", self.review_scene.path)
            return True
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to save review notes")
            self.review_notes_status.setText("Review note save failed.")
            QMessageBox.warning(self, "Unable to save review notes", str(error))
            return False

    def search(self, text: str) -> None:
        if not self.engine:
            return
        self.display_project(text)

    def select_entity(self, path: Path | None) -> None:
        if path is None or not self.engine:
            self.current_entity = None
            self.invalidate_analysis_preview()
            self.title_input.clear()
            self.type_input.setCurrentIndex(0)
            self.status_input.setCurrentIndex(0)
            self.pov_input.setCurrentText("")
            self.story_day_input.clear()
            self.characters_input.set_options([])
            self.locations_input.set_options([])
            self.plotlines_input.set_options([])
            self.description_input.clear()
            self.description_input.setEnabled(False)
            self.body_label.setText("Content")
            self.body_editor.clear()
            self.editor_tabs.setTabEnabled(1, False)
            self.editor_tabs.setTabEnabled(2, False)
            self.editor_tabs.setTabEnabled(3, False)
            self.clear_character_dashboard()
            self.clear_relationship_explorer()
            self.clear_context_builder()
            return
        entity = next((item for item in self.engine.entities if item.path == path), None)
        if entity is None:
            return
        self.load_entity(entity)

    def open_timeline_row(self, row: int, _column: int) -> None:
        if not self.engine:
            return
        item = self.timeline_table.item(row, 0)
        if item is None:
            return
        path = Path(item.data(Qt.ItemDataRole.UserRole))
        entity = next((item for item in self.engine.entities if item.path == path), None)
        if entity is not None:
            self.load_entity(entity)

    def load_entity(self, entity: StoryEntity) -> None:
        self.loading_editor = True
        self.current_entity = entity
        self.invalidate_analysis_preview()
        self.title_input.setText(entity.title)
        self.type_input.setCurrentText(entity.type)
        self.status_input.setCurrentText(str(entity.metadata.get("status", "draft")))
        self.pov_input.setCurrentText(str(entity.metadata.get("pov", "")))
        self.story_day_input.setText(str(entity.metadata.get("story_day", "")))
        self.characters_input.set_options(
            self._entity_titles("character"),
            self._metadata_list(entity, "characters"),
        )
        self.locations_input.set_options(
            self._entity_titles("location"),
            self._metadata_list(entity, "locations"),
        )
        self.plotlines_input.set_options(
            self._entity_titles("plotline"),
            self._metadata_list(entity, "plotlines"),
        )
        is_character = entity.type.strip().casefold().rstrip("s") == "character"
        self.description_input.setText(str(entity.metadata.get("description", "")))
        self.body_editor.setPlainText(entity.body)
        self.update_editor_for_type(entity.type)
        if is_character:
            self.refresh_character_dashboard(entity)
        else:
            self.clear_character_dashboard()
        self.editor_tabs.setTabEnabled(2, True)
        self.refresh_relationship_explorer(entity)
        self.editor_tabs.setTabEnabled(3, True)
        self.refresh_context_builder()
        self.loaded_entity_signature = self._file_signature(entity.path)
        self.editor_dirty = False
        self.save_status_label.setText("")
        self.loading_editor = False

    def update_editor_for_type(self, entity_type: str) -> None:
        normalized_type = entity_type.strip().casefold()
        is_scene = normalized_type in {"scene", "scenes"}
        description_labels = {
            "character": "Character description",
            "characters": "Character description",
            "location": "Location description",
            "locations": "Location description",
            "plotline": "Plotline description",
            "plotlines": "Plotline description",
            "research": "Research summary",
            "inbox": "Note summary",
            "asset": "Asset description",
        }
        description_label = description_labels.get(normalized_type)
        self.scene_fields.setVisible(is_scene)
        self.description_fields.setVisible(not is_scene and description_label is not None)
        if description_label:
            self.description_label.setText(description_label)
            self.description_input.setPlaceholderText(description_label)
        self.description_input.setEnabled(description_label is not None and not is_scene)

        body_labels = {
            "scene": "Scene text",
            "scenes": "Scene text",
            "character": "Biography",
            "characters": "Biography",
            "location": "Location notes",
            "locations": "Location notes",
            "plotline": "Plotline notes",
            "plotlines": "Plotline notes",
            "research": "Research notes",
            "inbox": "Inbox note",
            "asset": "Asset notes",
        }
        self.body_label.setText(body_labels.get(normalized_type, "Content"))

        is_character = normalized_type in {"character", "characters"}
        selected_entity_is_character = (
            self.current_entity is not None
            and self.current_entity.type.strip().casefold() in {"character", "characters"}
        )
        self.editor_tabs.setTabEnabled(1, is_character and selected_entity_is_character)

    def clear_character_dashboard(self) -> None:
        self.character_dashboard_title.setText("Select a character to view their dashboard.")
        self.character_dashboard_description.clear()
        self.character_dashboard_biography.clear()
        self.character_dashboard_appearances.clear()
        self.character_dashboard_locations.clear()
        self.character_dashboard_plotlines.clear()
        self.character_dashboard_table.setRowCount(0)

    def refresh_character_dashboard(self, character: StoryEntity) -> None:
        if not self.engine:
            return
        dashboard = self.engine.character_dashboard(character)
        self.character_dashboard_title.setText(character.title)
        self.character_dashboard_description.setText(
            str(character.metadata.get("description", "")) or "No description written yet."
        )
        self.character_dashboard_biography.setPlainText(character.body)
        self.character_dashboard_appearances.setText(
            f"{len(dashboard.appearances)} scene appearance(s)"
        )
        self.character_dashboard_locations.setText(
            ", ".join(dashboard.locations) or "None recorded"
        )
        self.character_dashboard_plotlines.setText(
            ", ".join(dashboard.plotlines) or "None recorded"
        )
        self.character_dashboard_table.setRowCount(len(dashboard.appearances))
        for row, appearance in enumerate(dashboard.appearances):
            for column, value in enumerate(
                (appearance.story_day, appearance.scene.title, appearance.role)
            ):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, str(appearance.scene.path))
                self.character_dashboard_table.setItem(row, column, item)

    def open_character_dashboard_scene(self, row: int, _column: int) -> None:
        if not self.engine:
            return
        item = self.character_dashboard_table.item(row, 0)
        if item is None:
            return
        path = Path(item.data(Qt.ItemDataRole.UserRole))
        scene = next((entity for entity in self.engine.entities if entity.path == path), None)
        if scene is not None:
            self.load_entity(scene)
            self.editor_tabs.setCurrentIndex(0)

    def clear_relationship_explorer(self) -> None:
        self.relationship_explorer_title.setText(
            "Select an item to explore its relationships."
        )
        self.relationship_explorer_summary.clear()
        self.relationship_explorer_table.setRowCount(0)

    def refresh_relationship_explorer(self, entity: StoryEntity) -> None:
        if not self.engine:
            return
        relationships = self.engine.relationships_for(entity)
        self.relationship_explorer_title.setText(f"Relationships for {entity.title}")
        self.relationship_explorer_summary.setText(
            f"{len(relationships)} direct relationship(s)"
        )
        self.relationship_explorer_table.setRowCount(len(relationships))
        for row, relationship in enumerate(relationships):
            values = (
                relationship.entity.type.title(),
                relationship.label,
                relationship.entity.title,
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, str(relationship.entity.path))
                item.setToolTip(relationship.relation.replace("_", " "))
                self.relationship_explorer_table.setItem(row, column, item)

    def open_relationship_entity(self, row: int, _column: int) -> None:
        if not self.engine:
            return
        item = self.relationship_explorer_table.item(row, 0)
        if item is None:
            return
        path = Path(item.data(Qt.ItemDataRole.UserRole))
        self.search_input.clear()
        if self.project_navigator.select_path(path):
            self.editor_tabs.setCurrentIndex(0)
            return
        related_entity = next(
            (entity for entity in self.engine.entities if entity.path == path),
            None,
        )
        if related_entity is not None:
            self.load_entity(related_entity)
            self.editor_tabs.setCurrentIndex(0)

    def clear_context_builder(self) -> None:
        self.context_builder_item_count = 0
        self.context_builder_summary.setText("Select an item to build context.")
        self.context_builder_preview.clear()

    def invalidate_analysis_preview(self, _index: int = 0) -> None:
        self.analysis_revision += 1
        self.prepared_analysis_context = None
        if hasattr(self, "analysis_context_preview"):
            self.analysis_context_preview.clear()
            self.analysis_findings_preview.clear()
            self.analysis_context_summary.setText(
                "Prepare and review context before approving an analysis."
            )
            self.analysis_status.setText("No analysis has been run.")
            self.analysis_context_tabs.setCurrentIndex(0)
            self.analysis_consent_checkbox.setChecked(False)
            self.update_analysis_controls()

    def analysis_options_changed(self, _value: object = None) -> None:
        if hasattr(self, "analysis_consent_checkbox"):
            self.analysis_revision += 1
            self.analysis_consent_checkbox.setChecked(False)
            self.analysis_findings_preview.clear()
            self.analysis_status.setText(
                "Analysis settings changed; approve and run analysis again."
            )
            self.update_analysis_controls()

    def update_analysis_controls(self, _checked: bool = False) -> None:
        if not hasattr(self, "run_analysis_button"):
            return
        has_context = self.prepared_analysis_context is not None
        has_model = bool(self.analysis_model_input.text().strip())
        approved = self.analysis_consent_checkbox.isChecked()
        running = self.analysis_thread is not None and self.analysis_thread.is_alive()
        self.run_analysis_button.setEnabled(
            bool(self.engine and has_context and has_model and approved and not running)
        )
        if hasattr(self, "cancel_analysis_button"):
            self.cancel_analysis_button.setEnabled(running)

    def prepare_analysis_context(self) -> None:
        self.analysis_consent_checkbox.setChecked(False)
        self.prepared_analysis_context = None
        self.analysis_context_preview.clear()
        self.analysis_findings_preview.clear()
        if not self.engine:
            self.analysis_status.setText("Open a project before preparing analysis.")
            self.update_analysis_controls()
            return

        try:
            if self.analysis_scope_input.currentData() == "selected":
                if self.current_entity is None:
                    raise ValueError("Select an item before preparing its context.")
                context = self.engine.build_context(
                    self.current_entity,
                    include_related=True,
                    include_body=True,
                ).text
                scope_description = (
                    f"Selected item and direct links from {self.current_entity.title}"
                )
            else:
                context = build_project_context(
                    self.engine.entities,
                    self.engine.project.root,
                )
                scope_description = f"Entire project ({len(self.engine.entities)} item(s))"
            try:
                kind = AnalysisKind(self.analysis_kind_input.currentData())
            except ValueError:
                raise ValueError("Select a valid analysis type.")
            AnalysisRequest(kind=kind, context=context)
        except ValueError as error:
            self.analysis_status.setText(str(error))
            self.update_analysis_controls()
            return

        self.prepared_analysis_context = context
        self.analysis_context_preview.setPlainText(context)
        self.analysis_context_summary.setText(
            f"{scope_description}; {len(context):,} characters. "
            "Preview only; nothing has been sent."
        )
        self.analysis_status.setText(
            "Review the context, then approve a local analysis."
        )
        self.analysis_context_tabs.setCurrentIndex(0)
        self.update_analysis_controls()

    def run_ai_analysis(self) -> None:
        if not self.engine or not self.prepared_analysis_context:
            self.analysis_status.setText("Prepare and review context before analysis.")
            return
        if not self.analysis_consent_checkbox.isChecked():
            self.analysis_status.setText("Approve local analysis before continuing.")
            return
        if self.analysis_thread is not None and self.analysis_thread.is_alive():
            return
        try:
            kind = AnalysisKind(self.analysis_kind_input.currentData())
        except ValueError:
            self.analysis_status.setText("Select a valid analysis type.")
            return
        try:
            request = AnalysisRequest(kind, self.prepared_analysis_context)
            provider = OllamaProvider(self.analysis_model_input.text())
        except ValueError as error:
            self.analysis_status.setText(str(error))
            return

        self.analysis_consent_checkbox.setChecked(False)
        self.analysis_findings_preview.clear()
        self.analysis_status.setText(
            f"Running {provider.display_name} analysis. This may take a while."
        )
        self.update_analysis_controls()
        worker = AnalysisWorker(provider, request)
        worker.completed.connect(self.analysis_completed)
        worker.failed.connect(self.analysis_failed)
        self.analysis_worker = worker
        self.active_analysis_revision = self.analysis_revision
        thread = Thread(target=worker.run, daemon=True)
        self.analysis_thread = thread
        thread.start()

    def cancel_ai_analysis(self) -> None:
        if self.analysis_thread is None or not self.analysis_thread.is_alive():
            return
        self.analysis_revision += 1
        self.analysis_status.setText(
            "Cancellation requested. Results already running locally will be discarded."
        )
        self.cancel_analysis_button.setEnabled(False)

    def analysis_completed(self, result: object) -> None:
        if self.active_analysis_revision != self.analysis_revision:
            self.analysis_status.setText(
                "Analysis finished for earlier settings; results were discarded."
            )
            self._release_analysis_worker()
            return
        if not isinstance(result, AnalysisResult):
            self.analysis_failed("The analysis provider returned an invalid result.")
            return
        if not result.findings:
            self.analysis_findings_preview.setPlainText(
                "No supported concerns were identified in the supplied context."
            )
        else:
            sections = []
            for index, finding in enumerate(result.findings, start=1):
                sections.extend(
                    [
                        f"Finding {index}: {finding.topic}",
                        f"Observation: {finding.observation}",
                        f"Evidence: {finding.evidence}",
                        f"Question for you: {finding.question}",
                        "",
                    ]
                )
            self.analysis_findings_preview.setPlainText("\n".join(sections).rstrip())
        self.analysis_context_tabs.setCurrentIndex(1)
        self.analysis_status.setText(
            "Analysis complete. Review findings critically; they are not saved to files."
        )
        self._release_analysis_worker()

    def analysis_failed(self, error: str) -> None:
        if self.active_analysis_revision != self.analysis_revision:
            self.analysis_status.setText(
                "Analysis ended for earlier settings; its result was discarded."
            )
            self._release_analysis_worker()
            return
        self.analysis_findings_preview.clear()
        self.analysis_status.setText(f"Analysis failed: {error}")
        self._release_analysis_worker()

    def _release_analysis_worker(self) -> None:
        self.analysis_worker = None
        self.analysis_thread = None
        self.active_analysis_revision = None
        self.update_analysis_controls()

    def refresh_context_builder(self, _checked: bool = False) -> None:
        if not self.engine or not self.current_entity:
            self.clear_context_builder()
            return
        bundle = self.engine.build_context(
            self.current_entity,
            include_related=self.include_related_checkbox.isChecked(),
            include_body=self.include_body_checkbox.isChecked(),
        )
        self.context_builder_preview.setPlainText(bundle.text)
        self.context_builder_item_count = len(bundle.entities)
        self.context_builder_summary.setText(
            f"{self.context_builder_item_count} item(s) included. "
            "Preview only; no AI service is contacted."
        )

    def copy_context(self) -> None:
        text = self.context_builder_preview.toPlainText()
        if not text:
            return
        QApplication.clipboard().setText(text)
        self.context_builder_summary.setText(
            f"Copied context for {self.context_builder_item_count} item(s) to the clipboard."
        )

    @staticmethod
    def _metadata_list(entity: StoryEntity, key: str) -> list[str]:
        value = entity.metadata.get(key, [])
        if isinstance(value, list):
            return [str(item) for item in value]
        if value is None or not str(value).strip():
            return []
        return [str(value)]

    @staticmethod
    def _join_metadata(entity: StoryEntity, key: str) -> str:
        value = entity.metadata.get(key, [])
        if isinstance(value, list):
            return ", ".join(str(item) for item in value)
        return "" if value is None else str(value)

    @staticmethod
    def _file_signature(path: Path) -> bytes | None:
        try:
            return path.read_bytes()
        except OSError:
            return None

    def _connect_autosave_signals(self) -> None:
        for widget in (
            self.title_input,
            self.status_input,
            self.type_input,
            self.pov_input,
            self.story_day_input,
            self.description_input,
            self.body_editor,
            self.characters_input,
            self.locations_input,
            self.plotlines_input,
        ):
            if hasattr(widget, "textChanged"):
                widget.textChanged.connect(self._mark_editor_dirty)
            if hasattr(widget, "currentTextChanged"):
                widget.currentTextChanged.connect(self._mark_editor_dirty)
        self.characters_input.model().itemChanged.connect(self._mark_editor_dirty)
        self.locations_input.model().itemChanged.connect(self._mark_editor_dirty)
        self.plotlines_input.model().itemChanged.connect(self._mark_editor_dirty)
        self.analysis_model_input.textChanged.connect(self._save_model_setting)

    def _save_model_setting(self, model: str) -> None:
        model = model.strip()
        if not model:
            return
        self.app_settings = load_settings()
        self.app_settings["ollama_model"] = model
        save_settings(self.app_settings)

    def change_theme(self, theme_name: str) -> None:
        if theme_name not in THEMES:
            return
        apply_theme(theme_name)
        self.app_settings = load_settings()
        self.app_settings["theme"] = theme_name
        if save_settings(self.app_settings):
            self.logger.info("Theme changed to %s", theme_name)
        else:
            self.logger.error("Could not persist theme setting")

    def _mark_editor_dirty(self, _value=None) -> None:
        if self.loading_editor or not self.current_entity:
            return
        self.editor_dirty = True
        self.save_status_label.setText("Unsaved...")
        self.autosave_timer.start()

    def autosave_current(self) -> None:
        if not self.editor_dirty or not self.current_entity:
            return
        if self.loaded_entity_signature is not None:
            current_signature = self._file_signature(self.current_entity.path)
            if current_signature != self.loaded_entity_signature:
                self.save_status_label.setText("External change detected")
                self._handle_external_change(self.current_entity)
                return
        self.save_status_label.setText("Saving...")
        self.save_current()

    def clear_current_editor(self) -> None:
        self.loading_editor = True
        self.current_entity = None
        self.loaded_entity_signature = None
        self.editor_dirty = False
        self.title_input.clear()
        self.body_editor.clear()
        self.save_status_label.clear()
        self.loading_editor = False

    def _handle_external_change(self, refreshed: StoryEntity) -> None:
        if self.loaded_entity_signature is None:
            self.load_entity(refreshed)
            return
        disk_signature = self._file_signature(refreshed.path)
        if disk_signature == self.loaded_entity_signature:
            self.current_entity = refreshed
            return

        if not self.editor_dirty:
            self.load_entity(refreshed)
            self.save_status_label.setText("Reloaded external change")
            self.logger.info("Reloaded external change in %s", refreshed.path)
            return

        if self._external_conflict_prompted:
            return
        self._external_conflict_prompted = True
        choice = QMessageBox.question(
            self,
            "External file change",
            f"{refreshed.title} changed outside Storyteller while it has unsaved edits.\n\n"
            "Reload the external file (discard app edits), overwrite it with app edits, "
            "or cancel and keep editing?",
            QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if choice == QMessageBox.StandardButton.Discard:
            self.load_entity(refreshed)
            self.save_status_label.setText("Reloaded external file")
            self.logger.info("Reloaded external file after conflict: %s", refreshed.path)
        elif choice == QMessageBox.StandardButton.Save:
            self.save_current()
            self.save_status_label.setText("App edits saved")
            self.logger.warning("Overwrote external change: %s", refreshed.path)
        else:
            self.save_status_label.setText("Conflict; choose next save")
            self.logger.warning("User deferred external edit conflict: %s", refreshed.path)
        self._external_conflict_prompted = False

    def save_current(self) -> None:
        if not self.engine or not self.current_entity:
            return
        try:
            entity = self.current_entity
            original_type = entity.type
            entity.title = self.title_input.text().strip() or "Untitled"
            entity.type = self.type_input.currentText().strip() or original_type
            entity.body = self.body_editor.toPlainText()
            entity.metadata["type"] = entity.type
            entity.metadata["title"] = entity.title
            entity.metadata["status"] = self.status_input.currentText().strip()
            is_scene = entity.type.strip().casefold() in {"scene", "scenes"}
            description_types = {
                "character",
                "characters",
                "location",
                "locations",
                "plotline",
                "plotlines",
                "research",
                "inbox",
                "asset",
            }
            if entity.type.strip().casefold() in description_types:
                entity.metadata["description"] = self.description_input.text().strip()
            if is_scene:
                entity.metadata["pov"] = self.pov_input.currentText().strip()
                entity.metadata["story_day"] = self.story_day_input.text().strip()
                entity.metadata["characters"] = self.characters_input.selected_values()
                entity.metadata["locations"] = self.locations_input.selected_values()
                entity.metadata["plotlines"] = self.plotlines_input.selected_values()
            elif original_type.strip().casefold() in {"scene", "scenes"}:
                for field in ("pov", "story_day", "characters", "locations", "plotlines"):
                    entity.metadata.pop(field, None)
            if entity.type != original_type:
                self.engine.reclassify_entity(entity, entity.type)
            else:
                self.engine.save_entity(entity)
            self.loaded_entity_signature = self._file_signature(entity.path)
            self.editor_dirty = False
            self.logger.info("Saved entity %s", entity.path)
            self.refresh_project()
            self.project_navigator.select_path(entity.path)
            self.save_status_label.setText("Saved")
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to save current entity")
            self.save_status_label.setText("Save failed")
            QMessageBox.warning(self, "Unable to save item", str(error))

    def create_entity_dialog(self) -> None:
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return
        entity_types = self.available_entity_types()
        entity_type, accepted = QInputDialog.getItem(
            self,
            "Create Item",
            "Item type:",
            entity_types,
            0,
            False,
        )
        if not accepted:
            return
        title, accepted = QInputDialog.getText(self, "Create Item", "Title:")
        if not accepted:
            return
        if not title.strip():
            QMessageBox.information(self, "Title required", "Enter a title for the new item.")
            return
        self.search_input.clear()
        try:
            entity = self.engine.create_entity(entity_type, title.strip())
            self.refresh_project()
            self.project_navigator.select_path(entity.path)
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to create item")
            QMessageBox.warning(self, "Unable to create item", str(error))

    def create_folder(self) -> None:
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return
        name, accepted = QInputDialog.getText(self, "Create Folder", "Folder name:")
        if not accepted:
            return
        parent = self.project_navigator.selected_folder() or self.engine.project.root
        try:
            folder = self.engine.create_folder(parent, name)
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to create folder")
            QMessageBox.warning(self, "Unable to create folder", str(error))
            return
        self.search_input.clear()
        self.refresh_project()
        self.project_navigator.select_path(folder)

    def move_entity(self, source_path: str, destination_path: str) -> None:
        if not self.engine:
            return
        try:
            entity = next(
                (item for item in self.engine.entities if item.path == Path(source_path)),
                None,
            )
            if entity is not None:
                moved_path = self.engine.move_entity(entity, Path(destination_path)).path
            else:
                moved_path = self.engine.move_file(Path(source_path), Path(destination_path))
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to move file")
            QMessageBox.warning(self, "Unable to move file", str(error))
            return
        self.search_input.clear()
        self.refresh_project()
        self.project_navigator.select_path(moved_path)

    def reorder_entities(self, directory: str, ordered_paths: list[str]) -> None:
        if not self.engine:
            return
        try:
            self.engine.reorder_entities(
                Path(directory),
                [Path(path) for path in ordered_paths],
            )
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to reorder files")
            QMessageBox.warning(self, "Unable to reorder files", str(error))
            return
        self.refresh_project()

    def closeEvent(self, event) -> None:
        self.autosave_timer.stop()
        self.review_autosave_timer.stop()
        if self.editor_dirty:
            self.save_current()
            if self.editor_dirty:
                self.autosave_timer.start()
                event.ignore()
                return
        if self.review_notes_dirty and not self.save_review_notes():
            self.review_autosave_timer.start()
            event.ignore()
            return
        if self.watcher:
            self.watcher.stop()
        if self.engine:
            self.engine.close()
        super().closeEvent(event)
