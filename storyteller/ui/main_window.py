from __future__ import annotations

import logging
import re
from pathlib import Path
import sys
import tempfile
from threading import Thread
import uuid
import wave
from datetime import datetime, timezone

from PySide6.QtCore import (
    QObject,
    QIODevice,
    QProcess,
    QStandardPaths,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtTextToSpeech import QTextToSpeech
from PySide6.QtGui import (
    QDesktopServices,
    QFont,
    QIcon,
    QKeySequence,
    QPixmap,
    QColor,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtMultimedia import (
    QAudio,
    QAudioDevice,
    QAudioFormat,
    QAudioSource,
    QAudioOutput,
    QMediaDevices,
    QMediaPlayer,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QFileDialog,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QMenu,
    QPushButton,
    QPlainTextEdit,
    QSplitter,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
    QTextBrowser,
    QTextEdit,
)

from storyteller.engine.story_engine import StoryEngine
from storyteller.engine.relationship_explorer import CORE_RELATIONSHIP_TYPES
from storyteller import __version__
from storyteller.engine.manuscript import assemble_markdown
from storyteller.engine.media_manager import MEDIA_TYPES, MediaManager
from storyteller.engine.spelling import (
    add_personal_word,
    add_project_word,
    check_spelling,
)
from storyteller.engine.voice_capture import save_voice_capture
from storyteller.ai.context import build_project_context
from storyteller.branding import APP_LOGO_PATH
from storyteller.ai.models import (
    AIProviderError,
    AnalysisFinding,
    AnalysisKind,
    AnalysisRequest,
    AnalysisResult,
)
from storyteller.ai.ollama_provider import OllamaProvider
from storyteller.logging_config import log_directory_path
from storyteller.models.project import PRESET_ENTITY_TYPES, StoryEntity
from storyteller.tts import DEFAULT_PIPER_VOICE, PIPER_VOICES
from storyteller.settings import load_settings, save_settings
from storyteller.updater import (
    ReleaseInfo,
    UpdateCheckWorker,
    UpdateDownloadWorker,
    WINDOWS_INSTALLER_NAME,
    automatic_update_check_due,
)
from storyteller.ui.themes import THEMES, apply_theme
from storyteller.ui.analysis_worker import AnalysisWorker
from storyteller.ui.focus_mode import FocusModeOverlay
from storyteller.ui.media_browser import MediaBrowser
from storyteller.ui.metadata_controls import CheckableComboBox
from storyteller.ui.project_navigator import ProjectNavigator
from storyteller.ui.timeline_graphic import TimelineGraphicView
from storyteller.ui.voice_transcription_worker import VoiceTranscriptionWorker
from storyteller.ui.piper_worker import PiperWorker
from storyteller.wiki import (
    WikiArticle,
    article_folder,
    load_articles,
    search_articles,
)


class LiveSpellingWorker(QObject):
    completed = Signal(int, object)

    def __init__(self, revision: int, text: str, project_root: Path):
        super().__init__()
        self.revision = revision
        self.text = text
        self.project_root = project_root

    def run(self) -> None:
        issues = check_spelling(self.text, self.project_root)
        misspelled = tuple(sorted({issue.word for issue in issues}))
        issues_payload = tuple(
            (issue.word, issue.suggestions)
            for issue in issues
        )
        self.completed.emit(
            self.revision,
            (misspelled, issues_payload),
        )
from storyteller.watcher.file_watcher import ProjectFileWatcher


MAX_RECENT_PROJECTS = 10
FEEDBACK_URL = (
    "https://github.com/darrellwolfe/The-Storyteller-Assistant/"
    "issues/new?template=feedback.yml"
)
LANDING_PAGE_URL = "https://darrellwolfe.github.io/The-Storyteller-Assistant/"
REPOSITORY_URL = "https://github.com/darrellwolfe/The-Storyteller-Assistant"
AI_SETUP_DOC_PATH = Path(__file__).parent.parent.parent / "AI_SETUP_GUIDE.md"


class ExternalChangeSignal(QObject):
    changed = Signal()


def _voice_audio_error_present(error: QAudio.Error) -> bool:
    return error.value != QAudio.Error.NoError.value


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("The Storyteller Assistant")
        self.setWindowIcon(QIcon(str(APP_LOGO_PATH)))
        self.resize(1100, 700)
        self.logger = logging.getLogger("storyteller.ui")
        self.app_settings = load_settings()
        saved_theme = str(self.app_settings.get("theme", "Dark")).strip()
        if saved_theme not in THEMES:
            saved_theme = "Dark"
        apply_theme(saved_theme)

        self.engine: StoryEngine | None = None
        self.watcher: ProjectFileWatcher | None = None
        self.current_entity: StoryEntity | None = None
        self.loaded_entity_signature: tuple[int, int] | None = None
        self.editor_dirty = False
        self.loading_editor = False
        self.refreshing_project = False
        self._external_conflict_prompted = False
        self.media_browser: MediaBrowser | None = None
        self.media_manager: MediaManager | None = None
        self.selected_entities: list[Path] = []  # For multi-select
        self.analysis_worker: AnalysisWorker | None = None
        self.analysis_thread: Thread | None = None
        self.prepared_analysis_context: str | None = None
        self.analysis_revision = 0
        self.active_analysis_revision: int | None = None
        self.analysis_installed_models: tuple[str, ...] | None = None
        self.analysis_approved = False
        self.analysis_user_question = ""
        self.review_scene: StoryEntity | None = None
        self.review_notes_signature: bytes | None = None
        self.review_notes_dirty = False
        self.loading_review_notes = False
        self.voice_audio_path: Path | None = None
        self.voice_temporary_directory: tempfile.TemporaryDirectory | None = None
        self.voice_wave_writer: wave.Wave_write | None = None
        self.voice_audio_source: QAudioSource | None = None
        self.voice_input_device: QIODevice | None = None
        self.voice_is_recording = False
        self.voice_transcription_worker: VoiceTranscriptionWorker | None = None
        self.voice_transcription_thread: Thread | None = None
        self.update_check_worker: UpdateCheckWorker | None = None
        self.update_check_thread: Thread | None = None
        self.update_download_worker: UpdateDownloadWorker | None = None
        self.update_download_thread: Thread | None = None
        self.update_check_automatic = False
        self.pending_update: ReleaseInfo | None = None
        self.current_media_path: Path | None = None
        self.current_media_pixmap: QPixmap | None = None
        self.live_spelling_revision = 0
        self.live_spelling_issues = {}
        self.live_spelling_worker: LiveSpellingWorker | None = None
        self.live_spelling_thread: Thread | None = None
        self.wiki_articles = load_articles()
        self.wiki_articles_by_id = {
            article.id: article for article in self.wiki_articles
        }
        self.text_to_speech: QTextToSpeech | None = None
        self.piper_player: QMediaPlayer | None = None
        self.piper_audio_output: QAudioOutput | None = None
        self.piper_worker: PiperWorker | None = None
        self.piper_thread: Thread | None = None
        self.piper_cancel_requested = False
        self.change_signal = ExternalChangeSignal()
        self.change_signal.changed.connect(self.refresh_project)

        self._build_ui()
        self._populate_read_aloud_voice_options()
        self.focus_overlay = FocusModeOverlay(self)
        self.focus_overlay.exit_requested.connect(self.exit_focus_mode)
        self.focus_overlay.settings_changed.connect(self._save_focus_mode_settings)
        self.theme_input.blockSignals(True)
        self.theme_input.setCurrentText(saved_theme)
        self.theme_input.blockSignals(False)
        self._apply_theme_selector_font()
        self._apply_editor_font_setting()
        self.refresh_recent_projects()
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setSingleShot(True)
        self.autosave_timer.setInterval(900)
        self.autosave_timer.timeout.connect(self.autosave_current)
        self.review_autosave_timer = QTimer(self)
        self.review_autosave_timer.setSingleShot(True)
        self.review_autosave_timer.setInterval(900)
        self.review_autosave_timer.timeout.connect(self.autosave_review_notes)
        self.live_spelling_timer = QTimer(self)
        self.live_spelling_timer.setSingleShot(True)
        self.live_spelling_timer.setInterval(650)
        self.live_spelling_timer.timeout.connect(self.refresh_live_spelling)
        self.optional_tabs.currentChanged.connect(self._optional_tab_changed)
        self.voice_capture_timer = QTimer(self)
        self.voice_capture_timer.setInterval(100)
        self.voice_capture_timer.timeout.connect(self._write_voice_input)
        self._connect_autosave_signals()
        saved_model = str(self.app_settings.get("ollama_model", "llama3.2")).strip()
        self.analysis_model_input.setCurrentText(saved_model or "llama3.2")
        saved_voice_model = str(self.app_settings.get("vosk_model_path", "")).strip()
        self.voice_model_path_input.setText(saved_voice_model)
        self.update_voice_capture_controls()
        if (
            sys.platform == "win32"
            and getattr(sys, "frozen", False)
            and automatic_update_check_due(
                self.app_settings.get("last_update_check")
            )
        ):
            QTimer.singleShot(5000, lambda: self.check_for_updates(automatic=True))

    def _build_ui(self) -> None:
        self._build_menus()
        root = QWidget()
        root_layout = QVBoxLayout(root)

        toolbar = QHBoxLayout()
        self.project_label = QLabel("No project open")
        self.save_status_label = QLabel("")
        self.save_status_label.setMinimumWidth(130)
        self.update_available_button = QPushButton("Update Available")
        self.update_available_button.setProperty("accent", "true")
        self.update_available_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_available_button.clicked.connect(self._show_pending_update)
        self.update_available_button.hide()
        self.theme_input = QComboBox()
        self.theme_input.setObjectName("themeSelector")
        self.theme_input.addItems(THEMES)
        self.theme_input.setToolTip("Choose the application theme")
        self._apply_theme_selector_font()
        self.theme_input.setMinimumWidth(160)
        self.theme_input.setMinimumHeight(42)
        self.theme_input.currentTextChanged.connect(self.change_theme)
        toolbar.addWidget(self.project_label)
        toolbar.addWidget(self.update_available_button)
        toolbar.addStretch()
        toolbar.addWidget(self.save_status_label)
        toolbar.addWidget(QLabel("Theme"))
        toolbar.addWidget(self.theme_input)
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
        self.project_navigator.media_selected.connect(self.select_media)
        self.project_navigator.media_import_requested.connect(self.import_dropped_media)
        self.project_navigator.media_navigation_requested.connect(
            self.navigate_media_preview
        )
        self.project_navigator.entities_selected.connect(self._handle_multi_select)
        self.project_navigator.move_requested.connect(self.move_entity)
        self.project_navigator.reclassify_requested.connect(
            self.reclassify_entities
        )
        self.project_navigator.reorder_requested.connect(self.reorder_entities)
        self.project_navigator.rename_requested.connect(self.rename_project_item)
        self.project_navigator.copy_requested.connect(self.copy_project_item)
        self.project_navigator.delete_requested.connect(self.delete_project_item)
        self.project_navigator.new_folder_requested.connect(self.create_folder)
        self.navigation_tabs.addTab(self.project_navigator, "Project")

        timeline_widget = QWidget()
        timeline_layout = QVBoxLayout(timeline_widget)
        timeline_layout.setContentsMargins(0, 0, 0, 0)
        self.timeline_warnings = QLabel("Open a project to view its timeline.")
        self.timeline_warnings.setWordWrap(True)
        timeline_mode_row = QHBoxLayout()
        self.timeline_graphic_button = QPushButton("Visual Timeline")
        self.timeline_table_button = QPushButton("Table")
        self.timeline_graphic_button.setCheckable(True)
        self.timeline_table_button.setCheckable(True)
        self.timeline_graphic_button.setChecked(True)
        self.timeline_graphic_button.setObjectName("timelineMode")
        self.timeline_table_button.setObjectName("timelineMode")
        self.timeline_mode_group = QButtonGroup(timeline_widget)
        self.timeline_mode_group.setExclusive(True)
        self.timeline_mode_group.addButton(self.timeline_graphic_button, 0)
        self.timeline_mode_group.addButton(self.timeline_table_button, 1)
        timeline_mode_row.addWidget(QLabel("View"))
        timeline_mode_row.addWidget(self.timeline_graphic_button)
        timeline_mode_row.addWidget(self.timeline_table_button)
        timeline_mode_row.addStretch()

        self.timeline_table = QTableWidget(0, 8)
        self.timeline_table.setHorizontalHeaderLabels(
            [
                "Day",
                "Time",
                "Order",
                "Scene",
                "POV",
                "Characters",
                "Locations",
                "Warnings",
            ]
        )
        self.timeline_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.timeline_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.timeline_table.setSortingEnabled(False)
        self.timeline_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch
        )
        self.timeline_table.horizontalHeader().setSectionResizeMode(
            7, QHeaderView.ResizeMode.Stretch
        )
        self.timeline_table.cellClicked.connect(self.open_timeline_row)
        self.timeline_graphic = TimelineGraphicView()
        self.timeline_graphic.scene_selected.connect(
            self.open_timeline_scene_path
        )
        self.timeline_views = QStackedWidget()
        self.timeline_views.addWidget(self.timeline_graphic)
        self.timeline_views.addWidget(self.timeline_table)
        self.timeline_mode_group.idClicked.connect(
            self.timeline_views.setCurrentIndex
        )
        timeline_layout.addWidget(self.timeline_warnings)
        timeline_layout.addLayout(timeline_mode_row)
        timeline_layout.addWidget(self.timeline_views)
        left_layout.addWidget(self.search_input)
        left_layout.addWidget(self.navigation_tabs)

        editor = QWidget()
        self.editor_panel_layout = QVBoxLayout(editor)
        metadata_layout = QHBoxLayout()

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Title")
        self.type_input = QComboBox()
        self.type_input.setEditable(False)
        self.type_input.addItems(list(PRESET_ENTITY_TYPES))
        self.type_input.currentTextChanged.connect(self.update_editor_for_type)
        self.status_input = QComboBox()
        self.status_input.setEditable(False)
        self.status_input.addItems(["draft", "revision", "final"])
        self.pov_input = QComboBox()
        self.pov_input.setEditable(False)
        self.pov_input.setPlaceholderText("Select point of view")
        self.story_day_input = QLineEdit()
        self.story_day_input.setPlaceholderText("Story day")
        self.scene_order_input = QLineEdit()
        self.scene_order_input.setPlaceholderText("1")
        self.time_of_day_input = QLineEdit()
        self.time_of_day_input.setPlaceholderText("08:30")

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

        self.metadata_row_widget = QWidget()
        self.metadata_row_widget.setLayout(metadata_layout)
        self.editor_panel_layout.addWidget(self.metadata_row_widget)
        description_layout = QHBoxLayout()
        description_layout.addWidget(self.description_label)
        description_layout.addWidget(self.description_input)
        self.description_fields = QWidget()
        self.description_fields.setLayout(description_layout)
        self.editor_panel_layout.addWidget(self.description_fields)
        second_row = QHBoxLayout()
        second_row.addWidget(QLabel("POV"))
        second_row.addWidget(self.pov_input)
        second_row.addWidget(QLabel("Story day"))
        second_row.addWidget(self.story_day_input)
        second_row.addWidget(QLabel("Scene order"))
        second_row.addWidget(self.scene_order_input)
        second_row.addWidget(QLabel("Time"))
        second_row.addWidget(self.time_of_day_input)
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
        self.editor_panel_layout.addWidget(self.scene_fields)

        self.body_label = QLabel("Content")
        self.editor_panel_layout.addWidget(self.body_label)
        read_aloud_layout = QHBoxLayout()
        self.read_aloud_button = QPushButton("Read Aloud")
        self.stop_read_aloud_button = QPushButton("Stop")
        self.read_aloud_voice_input = QComboBox()
        self.read_aloud_voice_input.setMinimumWidth(180)
        self.read_aloud_voice_input.setToolTip(
            "Choose a voice installed on this Windows device."
        )
        self.read_aloud_status = QLabel("")
        self.read_aloud_status.setWordWrap(True)
        self.stop_read_aloud_button.setEnabled(False)
        self.read_aloud_button.clicked.connect(self.start_read_aloud)
        self.stop_read_aloud_button.clicked.connect(self.stop_read_aloud)
        self.read_aloud_voice_input.currentIndexChanged.connect(
            self.change_read_aloud_voice
        )
        read_aloud_layout.addWidget(self.read_aloud_button)
        read_aloud_layout.addWidget(self.stop_read_aloud_button)
        self.read_aloud_engine_input = QComboBox()
        self.read_aloud_engine_input.addItem("Piper (local high quality)", "piper")
        self.read_aloud_engine_input.addItem("Windows voice", "windows")
        self.read_aloud_engine_input.setMinimumWidth(210)
        self.read_aloud_engine_input.setToolTip(
            "Piper uses natural voices bundled with Storyteller."
        )
        self.read_aloud_engine_input.currentIndexChanged.connect(
            self._populate_read_aloud_voice_options
        )
        read_aloud_layout.addWidget(QLabel("Engine"))
        read_aloud_layout.addWidget(self.read_aloud_engine_input)
        read_aloud_layout.addWidget(QLabel("Voice"))
        read_aloud_layout.addWidget(self.read_aloud_voice_input)
        self.get_piper_voices_button = QPushButton("Get More Piper Voices")
        self.get_piper_voices_button.clicked.connect(
            self.open_piper_voice_samples
        )
        read_aloud_layout.addWidget(self.get_piper_voices_button)
        self.focus_mode_button = QPushButton("Enter Focus Mode")
        self.focus_mode_button.setObjectName("focusModeButton")
        self.focus_mode_button.setProperty("accent", True)
        self.focus_mode_button.setMinimumHeight(44)
        self.focus_mode_button.setMinimumWidth(150)
        self.focus_mode_button.pressed.connect(
            lambda: self.focus_mode_button.setText("Opening Focus Mode...")
        )
        self.focus_mode_button.clicked.connect(self.toggle_focus_mode)
        read_aloud_layout.addWidget(self.focus_mode_button)
        read_aloud_layout.addWidget(self.read_aloud_status, 1)
        read_aloud_layout.addStretch()
        read_aloud_widget = QWidget()
        read_aloud_widget.setLayout(read_aloud_layout)
        read_aloud_widget.setHidden(True)
        self.read_aloud_widget = read_aloud_widget
        self.editor_panel_layout.addWidget(read_aloud_widget)
        self.body_editor = QPlainTextEdit()
        self.body_editor.setObjectName("storyEditor")
        self.body_editor.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.body_editor.customContextMenuRequested.connect(
            self.show_editor_spelling_context_menu
        )
        self.editor_panel_layout.addWidget(self.body_editor)
        self.media_preview_scroll = QScrollArea()
        self.media_preview_scroll.setWidgetResizable(True)
        self.media_preview_scroll.setHidden(True)
        self.media_preview_label = QLabel()
        self.media_preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.media_preview_scroll.setWidget(self.media_preview_label)
        self.editor_panel_layout.addWidget(self.media_preview_scroll)
        media_preview_controls = QHBoxLayout()
        self.media_preview_previous_button = QPushButton("Previous Image")
        self.media_preview_next_button = QPushButton("Next Image")
        self.media_preview_position_label = QLabel("")
        self.media_preview_position_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.media_preview_previous_button.clicked.connect(
            lambda: self.navigate_media_preview(-1)
        )
        self.media_preview_next_button.clicked.connect(
            lambda: self.navigate_media_preview(1)
        )
        media_preview_controls.addWidget(self.media_preview_previous_button)
        media_preview_controls.addWidget(self.media_preview_position_label, 1)
        media_preview_controls.addWidget(self.media_preview_next_button)
        self.media_preview_controls_widget = QWidget()
        self.media_preview_controls_widget.setLayout(media_preview_controls)
        self.media_preview_controls_widget.setHidden(True)
        self.editor_panel_layout.addWidget(self.media_preview_controls_widget)
        self.save_editor_button = QPushButton("Save")
        self.save_editor_button.clicked.connect(self.save_current)
        self.editor_panel_layout.addWidget(self.save_editor_button)

        self.editor_tabs = QTabWidget()
        self.editor_tabs.addTab(editor, "Editor")
        self.character_dashboard_tab = self._build_character_dashboard()
        self.editor_tabs.addTab(self.character_dashboard_tab, "Character Dashboard")
        self.character_progression_tab = self._build_character_progression()
        self.editor_tabs.addTab(self.character_progression_tab, "Power / Progression")
        
        self.optional_tabs = QTabWidget()
        self.relationship_explorer_tab = self._build_relationship_explorer()
        self.optional_tabs.addTab(self.relationship_explorer_tab, "Relationship Explorer")
        self.ai_analysis_tab = self._build_ai_analysis()
        self.optional_tabs.addTab(self.ai_analysis_tab, "Story Coach")
        self.review_mode_tab = self._build_review_mode()
        self.optional_tabs.addTab(self.review_mode_tab, "Review Mode")
        self.voice_capture_tab = self._build_voice_capture()
        self.optional_tabs.addTab(self.voice_capture_tab, "Voice Capture")
        self.media_browser_tab = QWidget()  # Placeholder, populated on project open
        self.optional_tabs.addTab(self.media_browser_tab, "Media")
        self.story_wiki_tab = self._build_story_wiki()
        self.optional_tabs.addTab(self.story_wiki_tab, "Story Wiki")
        self.wiki_tab = self._build_wiki()
        self.optional_tabs.addTab(self.wiki_tab, "Writer Reference")
        self.statistics_tab = self._build_statistics()
        self.optional_tabs.addTab(self.statistics_tab, "Statistics")
        self.optional_tabs.addTab(timeline_widget, "Timeline")
        self.plotline_arcs_tab = self._build_plotline_arcs()
        self.optional_tabs.addTab(self.plotline_arcs_tab, "Plotline Arcs")
        
        self.editor_tabs.addTab(self.optional_tabs, "More Tools")
        
        self.editor_tabs.setTabEnabled(1, False)
        self.editor_tabs.setTabEnabled(2, False)
        self.editor_tabs.setTabEnabled(3, False)
        self.update_editor_for_type(self.type_input.currentText())

        splitter.addWidget(left)
        splitter.addWidget(self.editor_tabs)
        splitter.setSizes([280, 820])
        root_layout.addWidget(splitter)
        self.setCentralWidget(root)

    def _build_statistics(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        scene_header = QLabel("Scene Statistics")
        scene_header.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(scene_header)
        self.scene_statistics_label = QLabel(
            "Select a scene to view live writing statistics."
        )
        self.scene_statistics_label.setWordWrap(True)
        layout.addWidget(self.scene_statistics_label)

        manuscript_header = QLabel("Manuscript Statistics")
        manuscript_header.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(manuscript_header)
        self.manuscript_statistics_label = QLabel("Open a project to view manuscript statistics.")
        self.manuscript_statistics_label.setWordWrap(True)
        layout.addWidget(self.manuscript_statistics_label)

        target_layout = QHBoxLayout()
        target_layout.addWidget(QLabel("Project target"))
        self.project_target_input = QSpinBox()
        self.project_target_input.setRange(0, 100_000_000)
        self.project_target_input.setSingleStep(1000)
        self.project_target_input.setSpecialValueText("No target")
        self.project_target_input.setSuffix(" words")
        self.project_target_input.valueChanged.connect(self.set_project_target)
        target_layout.addWidget(self.project_target_input)
        target_layout.addStretch()
        layout.addLayout(target_layout)

        layout.addStretch()
        return widget

    def _build_menus(self) -> None:
        def add_shortcut(action, shortcut) -> None:
            action.setShortcut(QKeySequence(shortcut))
            action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)

        project_menu = self.menuBar().addMenu("&Project")
        self.create_project_action = project_menu.addAction(
            "&Create Project...", self.create_project
        )
        add_shortcut(
            self.create_project_action,
            "Ctrl+Shift+P",
        )
        self.create_starter_project_action = project_menu.addAction(
            "Create &Starter Project...",
            self.create_starter_project,
        )
        self.open_project_action = project_menu.addAction(
            "&Open Project...", self.open_project
        )
        add_shortcut(
            self.open_project_action,
            QKeySequence.StandardKey.Open,
        )
        self.recent_projects_menu = project_menu.addMenu("Recent &Projects")
        self.save_action = project_menu.addAction(
            "&Save", self.save_current
        )
        add_shortcut(self.save_action, QKeySequence.StandardKey.Save)
        self.close_project_action = project_menu.addAction(
            "&Close Project", self.close_project
        )
        add_shortcut(
            self.close_project_action,
            QKeySequence.StandardKey.Close,
        )
        self.close_project_action.setEnabled(False)
        project_menu.addSeparator()
        self.new_folder_action = project_menu.addAction(
            "New &Folder...", self.create_folder
        )
        add_shortcut(self.new_folder_action, "Ctrl+Shift+N")
        self.new_item_action = project_menu.addAction(
            "New &Item...", self.create_entity_dialog
        )
        add_shortcut(self.new_item_action, QKeySequence.StandardKey.New)
        project_menu.addSeparator()
        self.import_action = project_menu.addAction(
            "&Import File...", self.import_file
        )
        add_shortcut(self.import_action, "Ctrl+I")
        self.export_action = project_menu.addAction(
            "E&xport Current Item...", self.export_current_item
        )
        add_shortcut(self.export_action, "Ctrl+Shift+E")
        project_menu.addAction(
            "Manuscript &Details...", self.edit_manuscript_details
        )
        project_menu.addAction(
            "Create &Manuscript...", self.create_manuscript
        )
        project_menu.addAction(
            "&Preview Manuscript...", self.preview_manuscript
        )
        project_menu.addAction(
            "Set &Author Name...", self.set_author_name
        )
        project_menu.addAction(
            "Collaboration S&tatus...",
            self.show_collaboration_status,
        )
        project_menu.addSeparator()
        self.backup_action = project_menu.addAction(
            "Create &Backup...", self.create_project_backup
        )
        add_shortcut(self.backup_action, "Ctrl+Shift+B")
        self.restore_action = project_menu.addAction(
            "&Restore from Backup...", self.restore_project_backup
        )
        add_shortcut(self.restore_action, "Ctrl+Shift+R")

        view_menu = self.menuBar().addMenu("&View")
        font_menu = view_menu.addMenu("Editor &Font")
        for label, family in (
            ("Serif - Georgia", "Georgia"),
            ("Sans serif - Segoe UI", "Segoe UI"),
            ("Readable - Verdana", "Verdana"),
        ):
            font_menu.addAction(
                label,
                lambda checked=False, selected=family: self.set_editor_font_family(selected),
            )
        size_menu = view_menu.addMenu("Editor Font &Size")
        for size in (12, 14, 16, 18, 20):
            size_menu.addAction(
                str(size),
                lambda checked=False, selected=size: self.set_editor_font_size(selected),
            )
        self.project_search_action = view_menu.addAction(
            "Find in &Project", self.focus_project_search
        )
        add_shortcut(
            self.project_search_action,
            QKeySequence.StandardKey.Find,
        )
        self.spelling_action = view_menu.addAction(
            "Check &Spelling", self.check_current_spelling
        )
        add_shortcut(self.spelling_action, "F7")
        self.previous_tab_action = view_menu.addAction(
            "Previous &Tab", lambda: self.cycle_editor_tab(-1)
        )
        add_shortcut(self.previous_tab_action, "Ctrl+PgUp")
        self.next_tab_action = view_menu.addAction(
            "Ne&xt Tab", lambda: self.cycle_editor_tab(1)
        )
        add_shortcut(self.next_tab_action, "Ctrl+PgDown")
        self.focus_mode_action = view_menu.addAction(
            "F&ocus Mode",
            self.toggle_focus_mode,
        )
        add_shortcut(self.focus_mode_action, "F11")

        help_menu = self.menuBar().addMenu("&Help")
        self.how_to_use_action = help_menu.addAction(
            "How to &Use...", self.show_how_to_use
        )
        add_shortcut(
            self.how_to_use_action,
            QKeySequence.StandardKey.HelpContents,
        )
        help_menu.addAction(
            "Keyboard &Shortcuts...", self.show_keyboard_shortcuts
        )
        help_menu.addSeparator()
        help_menu.addAction(
            "Visit &Project Website...", self.open_landing_page
        )
        help_menu.addAction(
            "Visit &Repository...", self.open_repository
        )
        help_menu.addAction(
            "&AI Setup & Usage...", self.show_ai_setup_guide
        )
        help_menu.addSeparator()
        self.check_updates_action = help_menu.addAction(
            "Check for &Updates...", self.check_for_updates
        )
        help_menu.addAction("Update &Channel...", self.choose_update_channel)
        help_menu.addAction("Open &Log Folder...", self.open_log_folder)
        help_menu.addAction("Send &Feedback...", self.send_feedback)
        help_menu.addAction("&About...", self.show_about)

    def open_log_folder(self) -> None:
        log_directory = log_directory_path()
        log_directory.mkdir(parents=True, exist_ok=True)
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(log_directory))):
            QMessageBox.information(
                self,
                "Application Log",
                f"The application log folder is:\n\n{log_directory}",
            )

    def send_feedback(self) -> None:
        if not QDesktopServices.openUrl(QUrl(FEEDBACK_URL)):
            QMessageBox.information(
                self,
                "Send feedback",
                "Open this address to send feedback:\n\n"
                "https://github.com/darrellwolfe/"
                "The-Storyteller-Assistant/issues/new"
                "?template=feedback.yml",
            )

    def choose_update_channel(self) -> None:
        current = str(self.app_settings.get("update_channel", "stable")).casefold()
        options = ["Stable", "Beta"]
        selected, accepted = QInputDialog.getItem(
            self,
            "Update Channel",
            "Receive updates from:",
            options,
            1 if current == "beta" else 0,
            False,
        )
        if not accepted:
            return
        self.app_settings["update_channel"] = selected.casefold()
        if save_settings(self.app_settings):
            QMessageBox.information(
                self,
                "Update channel saved",
                f"Storyteller will now check the {selected} update channel.",
            )
        else:
            QMessageBox.warning(
                self,
                "Could not save setting",
                "The update channel could not be saved.",
            )

    def check_for_updates(self, automatic: bool = False) -> None:
        if self.update_check_thread and self.update_check_thread.is_alive():
            return
        self.update_check_automatic = automatic
        channel = str(self.app_settings.get("update_channel", "stable")).casefold()
        if channel not in {"stable", "beta"}:
            channel = "stable"
        self.app_settings["last_update_check"] = datetime.now(
            timezone.utc
        ).isoformat()
        save_settings(self.app_settings)
        self.check_updates_action.setEnabled(False)
        if not automatic:
            self.save_status_label.setText("Checking for updates...")
        self.update_check_worker = UpdateCheckWorker(__version__, channel)
        self.update_check_worker.completed.connect(self._update_check_completed)
        self.update_check_worker.failed.connect(self._update_check_failed)
        self.update_check_thread = Thread(
            target=self.update_check_worker.run,
            name="storyteller-update-check",
            daemon=True,
        )
        self.update_check_thread.start()

    def _update_check_completed(self, release: ReleaseInfo | None) -> None:
        self.check_updates_action.setEnabled(True)
        self.save_status_label.clear()
        if release is None:
            self.pending_update = None
            self.update_available_button.hide()
            if not self.update_check_automatic:
                QMessageBox.information(
                    self,
                    "No updates available",
                    f"You are running the latest version ({__version__}).",
                )
            return
        self.pending_update = release
        self.update_available_button.setText("Update Available")
        self.update_available_button.setEnabled(True)
        self.update_available_button.show()
        if self.update_check_automatic:
            return
        self._show_pending_update()

    def _show_pending_update(self) -> None:
        release = self.pending_update
        if release is None:
            return
        preview = release.notes.strip()
        if len(preview) > 1200:
            preview = preview[:1197].rstrip() + "..."
        choice = QMessageBox.question(
            self,
            "Update available",
            f"{release.name} is available.\n\n"
            f"Installed version: {__version__}\n"
            f"Available version: {release.version}\n\n"
            f"{preview}\n\n"
            "Download and install this update?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if choice == QMessageBox.StandardButton.Yes:
            self._download_update(release)

    def _update_check_failed(self, message: str) -> None:
        self.check_updates_action.setEnabled(True)
        self.save_status_label.clear()
        if not self.update_check_automatic:
            QMessageBox.warning(self, "Update check failed", message)
        else:
            self.logger.warning("Automatic update check failed: %s", message)

    def _download_update(self, release: ReleaseInfo) -> None:
        downloads_directory = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DownloadLocation
        )
        if downloads_directory:
            update_directory = (
                Path(downloads_directory) / "The Storyteller Assistant" / "updates"
            )
        else:
            update_directory = (
                Path(tempfile.gettempdir()) / "The Storyteller Assistant" / "updates"
            )
        destination = update_directory / f"{release.version}-{WINDOWS_INSTALLER_NAME}"
        self.pending_update = release
        self.update_available_button.hide()
        self.check_updates_action.setEnabled(False)
        self.save_status_label.setText("Downloading update...")
        self.update_download_worker = UpdateDownloadWorker(release, destination)
        self.update_download_worker.completed.connect(self._update_download_completed)
        self.update_download_worker.failed.connect(self._update_download_failed)
        self.update_download_thread = Thread(
            target=self.update_download_worker.run,
            name="storyteller-update-download",
            daemon=True,
        )
        self.update_download_thread.start()

    def _update_download_completed(self, path: str) -> None:
        self.check_updates_action.setEnabled(True)
        self.save_status_label.clear()
        self.update_available_button.hide()
        installer = Path(path)
        choice = QMessageBox.question(
            self,
            "Install update",
            "The update was downloaded and its checksum was verified. "
            "Storyteller must close to install it. Install now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        if not self._start_verified_installer(installer):
            return
        if not self.close():
            QMessageBox.warning(
                self,
                "Installation canceled",
                "Close or save pending writing first, then check for updates again.",
            )
            return

    def _start_verified_installer(self, installer: Path) -> bool:
        success, _pid = QProcess.startDetached(str(installer), [])
        if success:
            return True

        success = QDesktopServices.openUrl(QUrl.fromLocalFile(str(installer)))
        if success:
            return True

        self.logger.error("Could not start verified installer: %s", installer)
        release_url = (
            self.pending_update.page_url
            if self.pending_update is not None
            else "https://github.com/darrellwolfe/The-Storyteller-Assistant/releases"
        )
        QMessageBox.critical(
            self,
            "Windows blocked the installer",
            "Windows Application Control blocked the downloaded installer.\n\n"
            f"The verified installer is at:\n{installer}\n\n"
            "Sign in to Windows and run the installer manually, or open the "
            "release page and download it again:\n"
            f"{release_url}\n\n"
            "The application has not been closed.",
        )
        self.check_updates_action.setEnabled(True)
        self.update_available_button.setEnabled(True)
        self.update_available_button.show()
        return False

    def _update_download_failed(self, message: str) -> None:
        self.check_updates_action.setEnabled(True)
        self.save_status_label.clear()
        if self.pending_update is not None:
            self.update_available_button.setEnabled(True)
            self.update_available_button.show()
        QMessageBox.warning(self, "Update download failed", message)

    def focus_project_search(self) -> None:
        if self.focus_overlay.isVisible():
            self.exit_focus_mode()
        self.search_input.setFocus()
        self.search_input.selectAll()

    def cycle_editor_tab(self, offset: int) -> None:
        enabled_tabs = [
            index
            for index in range(self.editor_tabs.count())
            if self.editor_tabs.isTabEnabled(index)
        ]
        if not enabled_tabs:
            return
        current = self.editor_tabs.currentIndex()
        if current not in enabled_tabs:
            self.editor_tabs.setCurrentIndex(enabled_tabs[0])
            return
        position = (enabled_tabs.index(current) + offset) % len(enabled_tabs)
        self.editor_tabs.setCurrentIndex(enabled_tabs[position])

    def edit_manuscript_details(self) -> None:
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return

        title, accepted = QInputDialog.getText(
            self,
            "Manuscript Title",
            "Title:",
            text=self.engine.project.manuscript_title,
        )
        if not accepted:
            return
        copyright_text, accepted = QInputDialog.getText(
            self,
            "Copyright",
            "Copyright text:",
            text=self.engine.project.copyright_text,
        )
        if not accepted:
            return
        dedication, accepted = QInputDialog.getText(
            self,
            "Dedication",
            "Dedication text:",
            text=self.engine.project.dedication,
        )
        if not accepted:
            return

        self.engine.project.manuscript_title = title.strip()
        self.engine.project.copyright_text = copyright_text.strip()
        self.engine.project.dedication = dedication.strip()
        try:
            self.engine.save_project_settings()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Unable to save manuscript details", str(error))

    def import_file(self) -> None:
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return
        source, accepted = QFileDialog.getOpenFileName(
            self,
            "Import Markdown or Text File",
            "",
            "Supported files (*.md *.markdown *.txt)",
        )
        if not accepted:
            return
        entity_type, accepted = QInputDialog.getItem(
            self,
            "Import Item",
            "Item type:",
            self.available_entity_types(),
            0,
            False,
        )
        if not accepted:
            return
        try:
            entity = self.engine.import_file(
                Path(source),
                entity_type=entity_type,
            )
            self.refresh_project()
            self.project_navigator.select_path(entity.path)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Unable to import file", str(error))

    def export_current_item(self) -> None:
        if not self.engine or not self.current_entity:
            QMessageBox.information(
                self,
                "Item required",
                "Select an item to export.",
            )
            return
        destination, accepted = QFileDialog.getSaveFileName(
            self,
            "Export Current Item",
            str(self.current_entity.path.with_suffix(".docx")),
            "Word Document (*.docx);;Markdown (*.md);;Plain text (*.txt)",
        )
        if not accepted:
            return
        try:
            self.engine.export_entities(
                Path(destination),
                [self.current_entity],
                title=self.current_entity.title,
            )
            QMessageBox.information(
                self,
                "Export complete",
                f"Exported {self.current_entity.title} successfully.",
            )
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Unable to export item", str(error))

    def set_author_name(self) -> None:
        if not self.engine:
            QMessageBox.information(
                self,
                "Project required",
                "Create or open a project first.",
            )
            return
        author_name, accepted = QInputDialog.getText(
            self,
            "Author Name",
            "Name written into coauthored Markdown metadata:",
            text=self.engine.project.author_name,
        )
        if not accepted:
            return
        try:
            self.engine.set_author_name(author_name)
        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Unable to save author name",
                str(error),
            )

    def show_collaboration_status(self) -> None:
        if not self.engine:
            QMessageBox.information(
                self,
                "Project required",
                "Create or open a project first.",
            )
            return
        author = self.engine.project.author_name or "No author name set"
        authored = sum(
            1
            for entity in self.engine.entities
            if entity.metadata.get("last_edited_by")
        )
        QMessageBox.information(
            self,
            "Provider-Folder Collaboration",
            f"Author: {author}\n"
            f"Tracked Markdown items: {authored}\n"
            "Coauthoring uses existing synced folders. External file conflicts "
            "are shown before app edits overwrite disk edits.",
        )

    def preview_manuscript(self) -> None:
        if not self.engine:
            QMessageBox.information(
                self,
                "Project required",
                "Create or open a project first.",
            )
            return
        preview_text = assemble_markdown(
            self.engine.entities,
            title=(
                self.engine.project.manuscript_title
                or self.engine.project.name
            ),
            copyright_text=self.engine.project.copyright_text,
            dedication=self.engine.project.dedication,
        )
        dialog = QDialog(self)
        dialog.setWindowTitle("Manuscript Preview")
        dialog.resize(900, 700)
        layout = QVBoxLayout(dialog)
        browser = QTextBrowser()
        browser.setPlainText(preview_text)
        layout.addWidget(browser)
        close_button = QPushButton("Close")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)
        dialog.exec()

    def run_storyql(self) -> None:
        if not self.engine:
            QMessageBox.information(
                self,
                "Project required",
                "Create or open a project first.",
            )
            return
        query, accepted = QInputDialog.getText(
            self,
            "Run StoryQL",
            "Query:",
            text='SELECT scenes WHERE status = draft ORDER BY story_day ASC',
        )
        if not accepted:
            return
        try:
            matches = self.engine.query_storyql(query)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Invalid StoryQL", str(error))
            return
        if not matches:
            QMessageBox.information(
                self,
                "StoryQL results",
                "No matching entities.",
            )
            return
        lines = [
            f"{entity.type.title()}: {entity.title}"
            for entity in matches
        ]
        QMessageBox.information(
            self,
            f"StoryQL - {len(matches)} result(s)",
            "\n".join(lines),
        )

    def create_manuscript(self) -> None:
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return
        title, accepted = QInputDialog.getText(
            self,
            "Create Manuscript",
            "Manuscript title:",
            text=self.engine.project.manuscript_title or self.engine.project.name,
        )
        if not accepted:
            return
        destination, accepted = QFileDialog.getSaveFileName(
            self,
            "Create Manuscript",
            str(self.engine.project.root / f"{title.strip() or 'Manuscript'}.docx"),
            "Word Document (*.docx);;Markdown (*.md);;Plain text (*.txt)",
        )
        if not accepted:
            return
        try:
            self.engine.project.manuscript_title = title.strip()
            self.engine.save_project_settings()
            self.engine.export_entities(
                Path(destination),
                self.engine.entities,
                title=title.strip(),
                copyright_text=self.engine.project.copyright_text,
                dedication=self.engine.project.dedication,
            )
            QMessageBox.information(
                self,
                "Manuscript created",
                f"Created manuscript with {len([item for item in self.engine.entities if item.type.casefold() in {'scene', 'scenes'}])} scene(s).",
            )
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Unable to create manuscript", str(error))

    def show_how_to_use(self) -> None:
        QMessageBox.information(
            self,
            "How to Use The Storyteller Assistant",
            "1. Choose Project > Create Project or Open Project.\n"
            "2. Choose Project > New Item to add a scene, character, location, "
            "plotline, research item, or inbox note.\n"
            "3. Edit the item's details and text, then select Save. Your work "
            "is stored as Markdown in the project folder.\n"
            "4. Use the Theme selector in the top toolbar to switch between "
            "Light, Dark, and Sepia.\n"
            "5. Browse the Project tree and the Timeline, Review Mode, Voice "
            "Capture, and Wiki tabs to organize and explore your work.\n"
            "For scenes, Story day accepts decimals, Scene order controls "
            "sequence within a day, and Time accepts 24-hour values such as "
            "08:30 or 18:00.\n"
            "6. Choose Project > Create Starter Project for a guided sample "
            "project.\n"
            "7. Choose Project > Create Backup or Restore from Backup to protect "
            "and recover your Markdown project.",
        )

    def show_keyboard_shortcuts(self) -> None:
        QMessageBox.information(
            self,
            "Keyboard Shortcuts",
            "Project\n"
            "  Ctrl+N          New item\n"
            "  Ctrl+O          Open project\n"
            "  Ctrl+S          Save current item\n"
            "  Ctrl+F4         Close project\n"
            "  Ctrl+Shift+P    Create project\n"
            "  Ctrl+Shift+N    New folder\n"
            "  Ctrl+I          Import file\n"
            "  Ctrl+Shift+E    Export current item\n"
            "  Ctrl+Shift+B    Create backup\n"
            "  Ctrl+Shift+R    Restore backup\n\n"
            "Workspace\n"
            "  Ctrl+F          Focus project search\n"
            "  Ctrl+click      Toggle item selection\n"
            "  Shift+click     Select a range of items\n"
            "  Ctrl+Shift+click  Extend selection by range\n"
            "  Ctrl+Left       Move a folder/item up one hierarchy level\n"
            "  Ctrl+Right      Move a folder/item into the previous folder\n"
            "  Right-click     Rename or move a folder/item\n"
            "  Right-click     Copy or delete a folder/item (confirmation required)\n"
            "  Ctrl+PgUp        Previous enabled tab\n"
            "  Ctrl+PgDown      Next enabled tab\n"
            "  F7              Check spelling (live highlights enabled)\n"
            "  F11             Toggle Focus Mode\n"
            "  Escape          Exit Focus Mode\n"
            "  F1              How to Use\n\n"
            "Menus use Alt-key mnemonics: Alt+P for Project, Alt+V for View, "
            "and Alt+H for Help. Standard editor controls such as undo, redo, "
            "cut, copy, paste, select all, and arrow-key navigation remain "
            "available in writing fields.",
        )

    def show_about(self) -> None:
        dialog = QMessageBox(self)
        dialog.setWindowTitle("About The Storyteller Assistant")
        dialog.setWindowIcon(self.windowIcon())
        dialog.setTextFormat(Qt.TextFormat.RichText)
        dialog.setText(
            "<b>The Storyteller Assistant</b><br><br>"
            f"Version {__version__}<br><br>"
            "An offline-first writing workspace that organizes stories in "
            "Markdown without writing them for you.<br><br>"
            "Licensed under the GNU Affero General Public License v3.0.<br><br>"
            "The displayed logo is temporary placeholder artwork.<br><br>"
            "Copyright © 2026 The Storyteller Assistant contributors.<br><br>"
            "Author: Darrell G Wolfe.<br><br>"
        )
        logo = QPixmap(str(APP_LOGO_PATH))
        if logo.isNull():
            self.logger.error("Could not load application logo from %s", APP_LOGO_PATH)
        else:
            dialog.setIconPixmap(
                logo.scaled(
                    160,
                    160,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
        dialog.exec()

    def open_landing_page(self) -> None:
        if not QDesktopServices.openUrl(QUrl(LANDING_PAGE_URL)):
            QMessageBox.information(
                self,
                "Visit Project Website",
                "Open this address in your browser:\n\n"
                f"{LANDING_PAGE_URL}",
            )

    def open_repository(self) -> None:
        if not QDesktopServices.openUrl(QUrl(REPOSITORY_URL)):
            QMessageBox.information(
                self,
                "Visit Repository",
                "Open this address in your browser:\n\n"
                f"{REPOSITORY_URL}",
            )

    def show_ai_setup_guide(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("AI Setup & Usage Guide")
        dialog.setWindowIcon(self.windowIcon())
        dialog.resize(800, 600)

        layout = QVBoxLayout(dialog)

        browser = QTextBrowser()
        browser.setMarkdown("")
        browser.setOpenExternalLinks(True)

        guide_path = AI_SETUP_DOC_PATH
        if not guide_path.exists() and getattr(sys, "_MEIPASS", None):
            bundled_guide = Path(sys._MEIPASS) / "AI_SETUP_GUIDE.md"
            if bundled_guide.exists():
                guide_path = bundled_guide

        if guide_path.exists():
            try:
                with open(guide_path, "r", encoding="utf-8") as f:
                    markdown_content = f.read()
                browser.setMarkdown(markdown_content)
            except Exception as e:
                self.logger.error(
                    "Could not load AI setup guide from %s: %s",
                    guide_path,
                    e,
                )
                browser.setMarkdown(
                    "# AI Setup Guide\n\n"
                    "Could not load the AI setup guide.\n\n"
                    "For more information, visit the repository:\n\n"
                    f"[GitHub Repository]({REPOSITORY_URL})"
                )
        else:
            browser.setMarkdown(
                "# AI Setup Guide\n\n"
                "The AI setup guide is not available in this installation.\n\n"
                "For more information, visit the repository:\n\n"
                f"[GitHub Repository]({REPOSITORY_URL})"
            )

        layout.addWidget(browser)

        button_layout = QHBoxLayout()
        close_button = QPushButton("Close")
        close_button.clicked.connect(dialog.accept)
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        layout.addLayout(button_layout)

        dialog.exec()

    def _build_plotline_arcs(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        title = QLabel("Plotline Arcs")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Filter"))
        self.plotline_arc_filter_input = QLineEdit()
        self.plotline_arc_filter_input.setPlaceholderText("Plotline, character, scene, or beat")
        filter_layout.addWidget(self.plotline_arc_filter_input, 1)
        filter_widget = QWidget()
        filter_widget.setLayout(filter_layout)
        layout.addWidget(filter_widget)
        self.plotline_arcs_table = QTableWidget(0, 5)
        self.plotline_arcs_table.setHorizontalHeaderLabels(
            ["Plotline", "Status", "Scenes", "Milestone Beats", "Milestones"]
        )
        self.plotline_arcs_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.plotline_arcs_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.plotline_arcs_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )
        self.plotline_arcs_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch
        )
        self.plotline_arcs_table.cellDoubleClicked.connect(
            self.open_plotline_arc_row
        )
        layout.addWidget(self.plotline_arcs_table)
        self.plotline_arc_filter_input.textChanged.connect(
            self.filter_plotline_arcs
        )
        return widget

    def _build_character_dashboard(self) -> QWidget:
        dashboard = QWidget()
        layout = QVBoxLayout(dashboard)
        selector_layout = QHBoxLayout()
        self.character_dashboard_selector = QComboBox()
        self.character_dashboard_selector.setAccessibleName(
            "Character Dashboard character"
        )
        self.character_dashboard_selector.currentIndexChanged.connect(
            self.display_selected_character_dashboard
        )
        selector_layout.addWidget(QLabel("Character"))
        selector_layout.addWidget(self.character_dashboard_selector, 1)
        self.character_dashboard_title = QLabel("Select a character to view their dashboard.")
        self.character_dashboard_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.character_dashboard_description = QLabel()
        self.character_dashboard_description.setWordWrap(True)
        self.character_dashboard_description.setMaximumHeight(60)
        self.character_dashboard_biography = QPlainTextEdit()
        self.character_dashboard_biography.setReadOnly(True)
        self.character_dashboard_biography.setPlaceholderText("No biography written yet.")
        self.character_dashboard_biography.setMaximumHeight(120)
        self.character_dashboard_appearances = QLabel()
        self.character_dashboard_appearances.setMaximumHeight(50)
        self.character_dashboard_locations = QLabel()
        self.character_dashboard_locations.setWordWrap(True)
        self.character_dashboard_locations.setMaximumHeight(60)
        self.character_dashboard_plotlines = QLabel()
        self.character_dashboard_plotlines.setWordWrap(True)
        self.character_dashboard_plotlines.setMaximumHeight(60)
        self.character_dashboard_table = QTableWidget(0, 3)
        self.character_dashboard_table.setHorizontalHeaderLabels(["Story day", "Scene", "Role"])
        self.character_dashboard_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.character_dashboard_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.character_dashboard_table.cellDoubleClicked.connect(
            self.open_character_dashboard_scene
        )
        layout.addLayout(selector_layout)
        layout.addWidget(self.character_dashboard_title)
        layout.addWidget(QLabel("Description"))
        layout.addWidget(self.character_dashboard_description)
        layout.addWidget(QLabel("Biography"))
        layout.addWidget(self.character_dashboard_biography)
        layout.addWidget(self.character_dashboard_appearances)
        layout.addWidget(QLabel("Locations visited"))
        layout.addWidget(self.character_dashboard_locations)
        layout.addWidget(QLabel("Plotlines"))
        layout.addWidget(self.character_dashboard_plotlines)
        layout.addWidget(QLabel("Scene appearances"))
        layout.addWidget(self.character_dashboard_table)
        layout.addStretch()
        return dashboard

    def _build_character_progression(self) -> QWidget:
        progression_widget = QWidget()
        layout = QVBoxLayout(progression_widget)
        
        selector_layout = QHBoxLayout()
        self.progression_character_selector = QComboBox()
        self.progression_character_selector.setAccessibleName(
            "Character Progression character"
        )
        self.progression_character_selector.currentIndexChanged.connect(
            self.refresh_character_progression_from_selector
        )
        selector_layout.addWidget(QLabel("Character"))
        selector_layout.addWidget(self.progression_character_selector, 1)
        layout.addLayout(selector_layout)
        
        self.progression_help_label = QLabel(
            "Select a character, then double-click a cell to edit. "
            "Use Add Row for an upgrade or snapshot, Add Column for a new stat or ability, "
            "and Save Table to write changes to Markdown."
        )
        self.progression_help_label.setWordWrap(True)
        layout.addWidget(self.progression_help_label)
        
        progression_controls = QHBoxLayout()
        self.progression_add_column_button = QPushButton("Add Column")
        self.progression_rename_column_button = QPushButton("Rename Column")
        self.progression_hide_column_button = QPushButton("Hide Column")
        self.progression_remove_column_button = QPushButton("Remove Column")
        self.progression_add_row_button = QPushButton("Add Row")
        self.progression_save_button = QPushButton("Save Table")
        for button in (
            self.progression_add_column_button,
            self.progression_rename_column_button,
            self.progression_hide_column_button,
            self.progression_remove_column_button,
            self.progression_add_row_button,
            self.progression_save_button,
        ):
            progression_controls.addWidget(button)
        progression_controls.addStretch()
        progression_controls_widget = QWidget()
        progression_controls_widget.setLayout(progression_controls)
        layout.addWidget(progression_controls_widget)
        
        progression_filter_layout = QHBoxLayout()
        progression_filter_layout.addWidget(QLabel("Filter"))
        self.progression_filter_input = QLineEdit()
        self.progression_filter_input.setPlaceholderText("Filter progression rows")
        progression_filter_layout.addWidget(self.progression_filter_input, 1)
        progression_filter_widget = QWidget()
        progression_filter_widget.setLayout(progression_filter_layout)
        layout.addWidget(progression_filter_widget)
        
        self.character_progression_table = QTableWidget(0, 0)
        self.character_progression_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectItems
        )
        self.character_progression_table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.character_progression_table.setAlternatingRowColors(True)
        self.character_progression_table.horizontalHeader().setSectionsMovable(True)
        layout.addWidget(self.character_progression_table)
        
        self.progression_status_label = QLabel(
            "Select a character to view and edit progression."
        )
        self.progression_status_label.setWordWrap(True)
        layout.addWidget(self.progression_status_label)
        
        self.progression_add_column_button.clicked.connect(
            self.add_progression_column
        )
        self.progression_rename_column_button.clicked.connect(
            self.rename_progression_column
        )
        self.progression_hide_column_button.clicked.connect(
            self.hide_progression_column
        )
        self.progression_remove_column_button.clicked.connect(
            self.remove_progression_column
        )
        self.progression_add_row_button.clicked.connect(
            self.add_progression_row
        )
        self.progression_save_button.clicked.connect(
            self.save_character_progression
        )
        self.progression_filter_input.textChanged.connect(
            self.filter_character_progression
        )
        
        return progression_widget

    def _build_relationship_explorer(self) -> QWidget:
        explorer = QWidget()
        layout = QVBoxLayout(explorer)
        selector_layout = QHBoxLayout()
        self.relationship_explorer_selector = QComboBox()
        self.relationship_explorer_selector.setAccessibleName(
            "Relationship Explorer item"
        )
        self.relationship_explorer_selector.currentIndexChanged.connect(
            self.display_selected_relationship_explorer
        )
        selector_layout.addWidget(QLabel("Item"))
        selector_layout.addWidget(self.relationship_explorer_selector, 1)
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
        layout.addLayout(selector_layout)
        layout.addWidget(self.relationship_explorer_title)
        layout.addWidget(self.relationship_explorer_summary)
        layout.addWidget(self.relationship_explorer_table)
        return explorer

    def _build_ai_analysis(self) -> QWidget:
        analysis = QWidget()
        layout = QVBoxLayout(analysis)
        intro = QLabel(
            "Choose the kind of help you want. Your Story Coach gives feedback "
            "and questions without rewriting your story."
        )
        intro.setWordWrap(True)
        intro.setObjectName("analysisIntro")
        layout.addWidget(intro)

        heading = QLabel("What would you like help with?")
        heading.setObjectName("analysisStepHeading")
        layout.addWidget(heading)

        self.analysis_kind_input = QComboBox()
        self.analysis_kind_input.addItem("Continuity", AnalysisKind.CONTINUITY)
        self.analysis_kind_input.addItem(
            "Character consistency", AnalysisKind.CHARACTER_CONSISTENCY
        )
        self.analysis_kind_input.addItem("Plot tracking", AnalysisKind.PLOT_TRACKING)
        self.analysis_kind_input.hide()
        self.analysis_scope_input = QComboBox()
        self.analysis_scope_input.addItem("Current item + linked items", "selected")
        self.analysis_scope_input.addItem("Whole project", "project")
        self.analysis_scope_input.hide()
        self.analysis_preset_group = QButtonGroup(analysis)
        self.analysis_preset_group.setExclusive(True)
        preset_grid = QGridLayout()
        for index, (label, kind_index, scope_index, tip) in enumerate(
            (
                (
                    "Quick Check\nContinuity and scene flow",
                    0,
                    0,
                    "Review the current item and its linked items.",
                ),
                (
                    "Character Review\nBehavior and consistency",
                    1,
                    0,
                    "Review character behavior in the current item and linked items.",
                ),
                (
                    "Plot Thread Review\nLoose or unresolved threads",
                    2,
                    0,
                    "Review plot threads in the current item and linked items.",
                ),
                (
                    "Full Story Review\nContinuity across the manuscript",
                    0,
                    1,
                    "Review the whole project for continuity.",
                ),
            )
        ):
            button = QPushButton(label)
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.setObjectName("analysisPreset")
            button.setToolTip(tip)
            button.setMinimumHeight(42)
            self.analysis_preset_group.addButton(button, index)
            button.clicked.connect(
                lambda _checked=False, selected=index, kind=kind_index, scope=scope_index: self.select_analysis_preset(
                    selected, kind, scope
                )
            )
            preset_grid.addWidget(button, index // 2, index % 2)
        layout.addLayout(preset_grid)

        local_setup = QWidget()
        local_setup.setObjectName("analysisSetupCard")
        local_setup_layout = QVBoxLayout(local_setup)
        local_setup_layout.addWidget(QLabel("Local reviewer"))
        model_row = QHBoxLayout()
        self.analysis_model_input = QComboBox()
        self.analysis_model_input.setEditable(True)
        self.analysis_model_input.setPlaceholderText("Choose a local reviewer")
        self.analysis_model_input.setToolTip(
            "Check Ollama Setup to show the models already installed on this computer."
        )
        model_row.addWidget(QLabel("Model"))
        model_row.addWidget(self.analysis_model_input, 1)
        self.analysis_setup_button = QPushButton("Check Ollama Setup")
        self.analysis_setup_button.clicked.connect(self.check_ollama_setup)
        model_row.addWidget(self.analysis_setup_button)
        local_setup_layout.addLayout(model_row)
        self.analysis_model_help = QLabel(
            "Your writing stays on this computer. Check setup to choose an "
            "available local reviewer."
        )
        self.analysis_model_help.setWordWrap(True)
        local_setup_layout.addWidget(self.analysis_model_help)
        layout.addWidget(local_setup)

        self.analysis_context_summary = QLabel(
            "Choose a review card, then start."
        )
        self.analysis_context_summary.setWordWrap(True)
        layout.addWidget(self.analysis_context_summary)
        buttons = QHBoxLayout()
        self.run_analysis_button = QPushButton("Start Review")
        self.run_analysis_button.setProperty("accent", True)
        self.run_analysis_button.setMinimumHeight(48)
        self.run_analysis_button.setEnabled(False)
        self.cancel_analysis_button = QPushButton("Cancel")
        self.cancel_analysis_button.setEnabled(False)
        self.run_analysis_button.clicked.connect(self.start_ai_review)
        self.cancel_analysis_button.clicked.connect(self.cancel_ai_analysis)
        buttons.addWidget(self.run_analysis_button)
        buttons.addWidget(self.cancel_analysis_button)
        layout.addLayout(buttons)

        self.analysis_status = QLabel("Choose a review to begin.")
        self.analysis_status.setObjectName("analysisStatus")
        self.analysis_status.setWordWrap(True)
        self.analysis_status.setProperty("status", "neutral")
        layout.addWidget(self.analysis_status)

        results_heading = QLabel("Story Coach Notes")
        results_heading.setObjectName("analysisStepHeading")
        layout.addWidget(results_heading)
        self.analysis_findings_preview = QPlainTextEdit()
        self.analysis_findings_preview.setReadOnly(True)
        self.analysis_findings_preview.setPlaceholderText(
            "Your review notes and questions will appear here."
        )
        layout.addWidget(self.analysis_findings_preview)

        self.analysis_model_input.currentTextChanged.connect(
            self.analysis_options_changed
        )
        self.analysis_scope_input.currentIndexChanged.connect(
            self.invalidate_analysis_preview
        )
        self.analysis_kind_input.currentIndexChanged.connect(
            self.analysis_options_changed
        )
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

    def _build_voice_capture(self) -> QWidget:
        voice = QWidget()
        layout = QVBoxLayout(voice)
        layout.addWidget(
            QLabel(
                "Record a voice note, transcribe it on this device with a local Vosk "
                "model, then review and save it to Inbox. Audio is never uploaded."
            )
        )

        model_row = QHBoxLayout()
        self.voice_model_path_input = QLineEdit()
        self.voice_model_path_input.setReadOnly(True)
        self.voice_model_path_input.setPlaceholderText("Choose a local Vosk model folder")
        self.voice_model_button = QPushButton("Choose Model Folder")
        self.voice_model_button.clicked.connect(self.choose_voice_model_folder)
        model_row.addWidget(self.voice_model_path_input, 1)
        model_row.addWidget(self.voice_model_button)
        layout.addLayout(model_row)

        self.voice_title_input = QLineEdit()
        self.voice_title_input.setPlaceholderText("Title for the Inbox voice note")
        self.voice_title_input.textChanged.connect(self.update_voice_capture_controls)
        layout.addWidget(self.voice_title_input)

        controls = QHBoxLayout()
        self.voice_record_button = QPushButton("Record")
        self.voice_stop_button = QPushButton("Stop")
        self.voice_transcribe_button = QPushButton("Transcribe Locally")
        self.voice_save_button = QPushButton("Save to Inbox")
        self.voice_discard_button = QPushButton("Discard")
        self.voice_record_button.clicked.connect(self.start_voice_recording)
        self.voice_stop_button.clicked.connect(self.stop_voice_recording)
        self.voice_transcribe_button.clicked.connect(self.transcribe_voice_capture)
        self.voice_save_button.clicked.connect(self.save_voice_note)
        self.voice_discard_button.clicked.connect(self.discard_voice_capture)
        for button in (
            self.voice_record_button,
            self.voice_stop_button,
            self.voice_transcribe_button,
            self.voice_save_button,
            self.voice_discard_button,
        ):
            controls.addWidget(button)
        layout.addLayout(controls)

        self.voice_status_label = QLabel("Choose a local model folder to enable transcription.")
        self.voice_status_label.setWordWrap(True)
        layout.addWidget(self.voice_status_label)
        layout.addWidget(QLabel("Transcript (editable before saving)"))
        self.voice_transcript_editor = QPlainTextEdit()
        self.voice_transcript_editor.setPlaceholderText(
            "Your reviewed transcript will appear here."
        )
        layout.addWidget(self.voice_transcript_editor, 1)
        return voice

    def _build_story_wiki(self) -> QWidget:
        story_wiki = QWidget()
        layout = QVBoxLayout(story_wiki)
        introduction = QLabel(
            "Editable pages for this project's characters, locations, scenes, "
            "plotlines, magic systems, research, and notes."
        )
        introduction.setWordWrap(True)
        layout.addWidget(introduction)

        search = QHBoxLayout()
        self.story_wiki_search_input = QLineEdit()
        self.story_wiki_search_input.setPlaceholderText(
            "Search Story Wiki pages"
        )
        self.story_wiki_search_input.textChanged.connect(
            self.refresh_story_wiki
        )
        search.addWidget(self.story_wiki_search_input, 1)
        layout.addLayout(search)

        content = QSplitter(Qt.Orientation.Horizontal)
        self.story_wiki_tree = QTreeWidget()
        self.story_wiki_tree.setHeaderHidden(True)
        self.story_wiki_tree.currentItemChanged.connect(
            self.show_story_wiki_page
        )

        page = QWidget()
        page_layout = QVBoxLayout(page)
        self.story_wiki_page_title = QLabel("Select a Story Wiki page")
        self.story_wiki_page_title.setWordWrap(True)
        self.story_wiki_page_title.setStyleSheet(
            "font-size: 24px; font-weight: bold;"
        )
        self.story_wiki_metadata = QLabel()
        self.story_wiki_metadata.setWordWrap(True)
        self.story_wiki_metadata.setStyleSheet("font-size: 14px;")
        self.story_wiki_backlinks = QLabel()
        self.story_wiki_backlinks.setWordWrap(True)
        self.story_wiki_body = QPlainTextEdit()
        self.story_wiki_body.setPlaceholderText(
            "Add editable notes for this story world page."
        )
        story_wiki_font = self.story_wiki_body.font()
        story_wiki_font.setPointSize(16)
        self.story_wiki_body.setFont(story_wiki_font)
        self.story_wiki_save_button = QPushButton("Save Story Wiki Page")
        self.story_wiki_save_button.setProperty("accent", True)
        self.story_wiki_save_button.setMinimumHeight(44)
        self.story_wiki_save_button.clicked.connect(
            self.save_story_wiki_page
        )
        self.story_wiki_save_button.setEnabled(False)
        page_layout.addWidget(self.story_wiki_page_title)
        page_layout.addWidget(self.story_wiki_metadata)
        page_layout.addWidget(self.story_wiki_backlinks)
        page_layout.addWidget(self.story_wiki_body, 1)
        page_layout.addWidget(self.story_wiki_save_button)

        content.addWidget(self.story_wiki_tree)
        content.addWidget(page)
        content.setSizes([320, 680])
        layout.addWidget(content, 1)
        self.story_wiki_entity_path: Path | None = None
        return story_wiki

    def refresh_story_wiki(self, *_args) -> None:
        if not hasattr(self, "story_wiki_tree"):
            return
        if not self.engine:
            self.story_wiki_tree.blockSignals(True)
            self.story_wiki_tree.clear()
            self.story_wiki_tree.blockSignals(False)
            self.story_wiki_page_title.setText("Open a project to use Story Wiki")
            self.story_wiki_metadata.clear()
            self.story_wiki_backlinks.clear()
            self.story_wiki_body.clear()
            self.story_wiki_save_button.setEnabled(False)
            self.story_wiki_entity_path = None
            return

        query = getattr(
            self,
            "story_wiki_search_input",
            None,
        )
        query_text = query.text().strip().casefold() if query else ""
        grouped: dict[str, list[StoryEntity]] = {}
        for entity in self.engine.entities:
            entity_type = entity.type.strip().casefold().rstrip("s")
            if entity_type not in {
                "scene",
                "character",
                "location",
                "plotline",
                "magic system",
                "research",
                "note",
                "inbox",
            }:
                continue
            if query_text and (
                query_text not in entity.title.casefold()
                and query_text not in entity.body.casefold()
                and query_text not in str(entity.metadata).casefold()
            ):
                continue
            label = {
                "scene": "Scenes",
                "character": "Characters",
                "location": "Locations",
                "plotline": "Plotlines",
                "magic system": "Magic Systems",
                "research": "Research",
                "note": "Notes",
                "inbox": "Inbox",
            }[entity_type]
            grouped.setdefault(label, []).append(entity)

        selected_path = (
            str(self.story_wiki_entity_path)
            if self.story_wiki_entity_path is not None
            else None
        )
        self.story_wiki_tree.blockSignals(True)
        self.story_wiki_tree.clear()
        selected_item = None
        for group_name in sorted(grouped, key=str.casefold):
            group_item = QTreeWidgetItem([f"{group_name} ({len(grouped[group_name])})"])
            self.story_wiki_tree.addTopLevelItem(group_item)
            group_item.setExpanded(True)
            for entity in sorted(
                grouped[group_name],
                key=lambda item: item.title.casefold(),
            ):
                page_item = QTreeWidgetItem([entity.title])
                page_item.setData(
                    0,
                    Qt.ItemDataRole.UserRole,
                    str(entity.path),
                )
                group_item.addChild(page_item)
                if str(entity.path) == selected_path:
                    selected_item = page_item
        self.story_wiki_tree.blockSignals(False)
        if selected_item is not None:
            self.story_wiki_tree.setCurrentItem(selected_item)
        elif grouped:
            first_group = self.story_wiki_tree.topLevelItem(0)
            if first_group is not None and first_group.childCount():
                self.story_wiki_tree.setCurrentItem(first_group.child(0))
        else:
            self.story_wiki_entity_path = None
            self.story_wiki_page_title.setText("No Story Wiki pages found")
            self.story_wiki_metadata.clear()
            self.story_wiki_backlinks.clear()
            self.story_wiki_body.clear()
            self.story_wiki_save_button.setEnabled(False)

    def show_story_wiki_page(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if current is None or not self.engine:
            return
        path_value = current.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(path_value, str):
            return
        entity = next(
            (
                item
                for item in self.engine.entities
                if str(item.path) == path_value
            ),
            None,
        )
        if entity is None:
            return
        self.story_wiki_entity_path = entity.path
        self.story_wiki_page_title.setText(entity.title)
        metadata = [
            f"Type: {entity.type}",
            f"Status: {entity.metadata.get('status', 'draft')}",
        ]
        for key in ("description", "pov", "story_day", "scene_order", "time_of_day"):
            if entity.metadata.get(key):
                metadata.append(f"{key.replace('_', ' ').title()}: {entity.metadata[key]}")
        self.story_wiki_metadata.setText("  •  ".join(metadata))
        try:
            relationships = self.engine.relationships_for(entity)
        except Exception:
            relationships = []
        if relationships:
            backlinks = ", ".join(
                f"{relationship.entity.title} ({relationship.label})"
                for relationship in relationships
            )
            self.story_wiki_backlinks.setText(f"Related pages: {backlinks}")
        else:
            self.story_wiki_backlinks.setText("Related pages: None")
        self.story_wiki_body.setPlainText(entity.body)
        self.story_wiki_save_button.setEnabled(True)

    def save_story_wiki_page(self) -> None:
        if not self.engine or self.story_wiki_entity_path is None:
            return
        entity = next(
            (
                item
                for item in self.engine.entities
                if item.path == self.story_wiki_entity_path
            ),
            None,
        )
        if entity is None:
            QMessageBox.warning(
                self,
                "Story Wiki",
                "That Story Wiki page is no longer available.",
            )
            return
        entity.body = self.story_wiki_body.toPlainText()
        try:
            self.engine.save_entity(entity)
            self.refresh_project()
            self.save_status_label.setText("Story Wiki page saved")
        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Unable to save Story Wiki page",
                str(error),
            )

    def _build_wiki(self) -> QWidget:
        wiki = QWidget()
        layout = QVBoxLayout(wiki)
        introduction = QLabel(
            "Browse story craft and worldbuilding reference notes. These are "
            "descriptive ideas, not rules; nothing here is applied to your project."
        )
        introduction.setWordWrap(True)
        layout.addWidget(introduction)

        filters = QHBoxLayout()
        self.wiki_search_input = QLineEdit()
        self.wiki_search_input.setPlaceholderText(
            "Search folders, article titles, and descriptions"
        )
        self.wiki_search_input.textChanged.connect(self.refresh_wiki_results)
        filters.addWidget(self.wiki_search_input, 1)
        layout.addLayout(filters)

        content = QSplitter(Qt.Orientation.Horizontal)
        self.wiki_folder_tree = QTreeWidget()
        self.wiki_folder_tree.setHeaderHidden(True)
        self.wiki_folder_tree.currentItemChanged.connect(self.show_wiki_article)
        article_panel = QWidget()
        article_layout = QVBoxLayout(article_panel)
        self.wiki_article_title = QLabel("Select a reference article")
        self.wiki_article_title.setWordWrap(True)
        self.wiki_article_title.setStyleSheet("font-size: 24px; font-weight: bold;")
        self.wiki_article_category = QLabel("")
        self.wiki_article_category.setWordWrap(True)
        self.wiki_article_category.setStyleSheet("font-size: 14px;")
        self.wiki_article_description = QPlainTextEdit()
        self.wiki_article_description.setReadOnly(True)
        wiki_description_font = self.wiki_article_description.font()
        wiki_description_font.setPointSize(16)
        self.wiki_article_description.setFont(wiki_description_font)
        self.wiki_article_source = QLabel("")
        self.wiki_article_source.setWordWrap(True)
        self.wiki_article_source.setStyleSheet("font-size: 13px;")
        article_layout.addWidget(self.wiki_article_title)
        article_layout.addWidget(self.wiki_article_category)
        article_layout.addWidget(self.wiki_article_description, 1)
        article_layout.addWidget(self.wiki_article_source)
        content.addWidget(self.wiki_folder_tree)
        content.addWidget(article_panel)
        content.setSizes([320, 680])
        layout.addWidget(content, 1)
        self.wiki_result_count = QLabel("")
        layout.addWidget(self.wiki_result_count)
        self.refresh_wiki_results()
        return wiki

    def refresh_wiki_results(self, *_args) -> None:
        if not hasattr(self, "wiki_folder_tree"):
            return
        results = search_articles(
            self.wiki_articles,
            self.wiki_search_input.text(),
        )
        self.wiki_folder_tree.blockSignals(True)
        self.wiki_folder_tree.clear()
        folders: dict[str, dict[str, list[WikiArticle]]] = {}
        for article in results:
            folders.setdefault(article_folder(article), {}).setdefault(
                article.section, []
            ).append(article)
        for folder_name in sorted(folders, key=str.casefold):
            sections = folders[folder_name]
            article_count = sum(len(articles) for articles in sections.values())
            folder_item = QTreeWidgetItem([f"{folder_name} ({article_count})"])
            self.wiki_folder_tree.addTopLevelItem(folder_item)
            folder_item.setExpanded(True)
            for section_name in sorted(sections, key=str.casefold):
                section_articles = sections[section_name]
                section_item = QTreeWidgetItem(
                    [f"{section_name} ({len(section_articles)})"]
                )
                folder_item.addChild(section_item)
                for article in section_articles:
                    item = QTreeWidgetItem([article.title])
                    item.setData(0, Qt.ItemDataRole.UserRole, article.id)
                    section_item.addChild(item)
        self.wiki_folder_tree.blockSignals(False)
        self.wiki_result_count.setText(
            f"{len(results)} reference article"
            f"{'' if len(results) == 1 else 's'}"
        )
        self.show_wiki_article(
            self.wiki_folder_tree.currentItem(),
            None,
        )

    def show_wiki_article(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        article_id = (
            current.data(0, Qt.ItemDataRole.UserRole)
            if current is not None
            else None
        )
        article = (
            self.wiki_articles_by_id.get(str(article_id))
            if isinstance(article_id, str)
            else None
        )
        if article is None:
            has_folders = self.wiki_folder_tree.topLevelItemCount() > 0
            self.wiki_article_title.setText(
                current.text(0).rsplit(" (", 1)[0]
                if current is not None
                else (
                    "Select a reference article"
                    if has_folders
                    else "No matching reference articles"
                )
            )
            self.wiki_article_category.clear()
            self.wiki_article_description.setPlainText(
                "Choose a reference article from this folder."
                if current is not None
                else (
                    "Open a topic folder and select a reference article."
                    if has_folders
                    else ""
                )
            )
            self.wiki_article_source.clear()
            return
        self.wiki_article_title.setText(article.title)
        self.wiki_article_category.setText(
            f"{article_folder(article)}  ·  {article.section}"
        )
        self.wiki_article_description.setPlainText(article.description)
        self.wiki_article_source.setText(f"Reference source: {article.source}")

    def choose_voice_model_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "Choose local Vosk model folder",
            self.voice_model_path_input.text(),
        )
        if not selected:
            return
        self.voice_model_path_input.setText(selected)
        self.app_settings = load_settings()
        self.app_settings["vosk_model_path"] = selected
        if not save_settings(self.app_settings):
            self.logger.error("Could not save local Vosk model folder setting")
            QMessageBox.warning(
                self,
                "Settings not saved",
                "The model folder is selected for this session, but could not be saved.",
            )
        self.update_voice_capture_controls()

    def _supported_voice_format(
        self, device: QAudioDevice
    ) -> QAudioFormat | None:
        for sample_rate in (16000, 22050, 44100, 48000):
            audio_format = QAudioFormat()
            audio_format.setSampleRate(sample_rate)
            audio_format.setChannelCount(1)
            audio_format.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            if device.isFormatSupported(audio_format):
                return audio_format
        return None

    def start_voice_recording(self) -> None:
        if not self.engine:
            return
        if self.voice_audio_path is not None:
            QMessageBox.information(
                self,
                "Voice note pending",
                "Save or discard the current voice note before recording another.",
            )
            return

        device = QMediaDevices.defaultAudioInput()
        if device.isNull():
            QMessageBox.warning(
                self,
                "Microphone unavailable",
                "No microphone is available. Connect a microphone and try again.",
            )
            return
        audio_format = self._supported_voice_format(device)
        if audio_format is None:
            QMessageBox.warning(
                self,
                "Unsupported microphone format",
                "The selected microphone does not support a mono 16-bit PCM format.",
            )
            return

        try:
            self.voice_temporary_directory = tempfile.TemporaryDirectory(
                prefix="storyteller-voice-"
            )
        except OSError as error:
            self.logger.exception("Unable to create temporary voice recording")
            QMessageBox.warning(self, "Recording could not start", str(error))
            return
        self.voice_audio_path = Path(self.voice_temporary_directory.name) / "capture.wav"
        if not self.voice_title_input.text().strip():
            self.voice_title_input.setText(
                f"Voice note {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            )
        audio_source: QAudioSource | None = None
        try:
            self.voice_wave_writer = wave.open(str(self.voice_audio_path), "wb")
            self.voice_wave_writer.setnchannels(1)
            self.voice_wave_writer.setsampwidth(2)
            self.voice_wave_writer.setframerate(audio_format.sampleRate())
            self.voice_wave_writer.setcomptype("NONE", "not compressed")
            audio_source = QAudioSource(device, audio_format, self)
            audio_source.stateChanged.connect(self._voice_audio_state_changed)
            input_device = audio_source.start()
            if _voice_audio_error_present(audio_source.error()) or input_device is None:
                audio_source.stop()
                audio_source.deleteLater()
                self.voice_wave_writer.close()
                self.voice_wave_writer = None
                self._clear_pending_voice_capture()
                QMessageBox.warning(
                    self,
                    "Recording could not start",
                    "The microphone could not be opened for recording.",
                )
                return
        except (OSError, RuntimeError, wave.Error) as error:
            self.logger.exception("Unable to start voice recording")
            if audio_source is not None:
                audio_source.stop()
                audio_source.deleteLater()
            self._clear_pending_voice_capture()
            QMessageBox.warning(self, "Recording could not start", str(error))
            return

        self.voice_audio_source = audio_source
        self.voice_input_device = input_device
        self.voice_is_recording = True
        self.voice_capture_timer.start()
        self.voice_status_label.setText(
            f"Recording from {device.description()} at {audio_format.sampleRate()} Hz."
        )
        self.update_voice_capture_controls()

    def _write_voice_input(self) -> None:
        if (
            not self.voice_is_recording
            or self.voice_input_device is None
            or self.voice_wave_writer is None
        ):
            return
        try:
            audio_data = self.voice_input_device.readAll()
            if audio_data.isEmpty():
                return
            self.voice_wave_writer.writeframes(bytes(audio_data))
        except (OSError, RuntimeError, ValueError, wave.Error) as error:
            self.logger.exception("Unable to write voice recording")
            self._stop_voice_audio(drain=False)
            self._clear_pending_voice_capture()
            QMessageBox.warning(self, "Recording failed", str(error))

    def _voice_audio_state_changed(self, _state: QAudio.State) -> None:
        if (
            self.voice_is_recording
            and self.voice_audio_source is not None
            and _voice_audio_error_present(self.voice_audio_source.error())
        ):
            error = self.voice_audio_source.error()
            self.logger.error("Microphone recording stopped with audio error: %s", error)
            self.stop_voice_recording()
            self.voice_status_label.setText(
                f"Recording stopped because of a microphone error: {error.name}."
            )
            self.update_voice_capture_controls()

    def _stop_voice_audio(self, drain: bool = True) -> None:
        self.voice_capture_timer.stop()
        if drain:
            self._write_voice_input()
        self.voice_is_recording = False
        source = self.voice_audio_source
        self.voice_audio_source = None
        self.voice_input_device = None
        if source is not None:
            source.stop()
            source.deleteLater()
        if not self._close_voice_wave_writer():
            self._clear_pending_voice_capture()

    def _close_voice_wave_writer(self) -> bool:
        writer = self.voice_wave_writer
        self.voice_wave_writer = None
        if writer is None:
            return True
        try:
            writer.close()
        except (OSError, wave.Error) as error:
            self.logger.exception("Unable to finalize voice recording")
            QMessageBox.warning(self, "Recording failed", str(error))
            return False
        return True

    def stop_voice_recording(self) -> None:
        if not self.voice_is_recording:
            return
        self._stop_voice_audio()
        if self.voice_audio_path is None:
            return
        try:
            with wave.open(str(self.voice_audio_path), "rb") as recording:
                if recording.getnframes() == 0:
                    self._clear_pending_voice_capture()
                    self.voice_status_label.setText(
                        "No audio was captured. Check the microphone and try again."
                    )
                else:
                    self.voice_status_label.setText(
                        "Recording ready. Transcribe it locally or save the audio to Inbox."
                    )
        except (OSError, wave.Error) as error:
            self.logger.exception("Unable to finalize voice recording")
            self._clear_pending_voice_capture()
            QMessageBox.warning(self, "Recording failed", str(error))
        self.update_voice_capture_controls()

    def transcribe_voice_capture(self) -> None:
        if (
            self.voice_audio_path is None
            or self.voice_is_recording
            or self.voice_transcription_thread is not None
        ):
            return
        model_path_value = self.voice_model_path_input.text().strip()
        if not model_path_value or not Path(model_path_value).is_dir():
            QMessageBox.warning(
                self,
                "Local model unavailable",
                "Choose an available local Vosk model folder before transcribing.",
            )
            return
        model_path = Path(model_path_value)
        self.voice_transcription_worker = VoiceTranscriptionWorker(
            self.voice_audio_path, model_path
        )
        self.voice_transcription_worker.completed.connect(
            self._voice_transcription_completed
        )
        self.voice_transcription_worker.failed.connect(self._voice_transcription_failed)
        self.voice_transcription_thread = Thread(
            target=self.voice_transcription_worker.run,
            name="voice-transcription",
            daemon=True,
        )
        self.voice_status_label.setText("Transcribing locally...")
        self.update_voice_capture_controls()
        try:
            self.voice_transcription_thread.start()
        except RuntimeError as error:
            self.logger.exception("Unable to start local transcription")
            self.voice_transcription_thread = None
            self.voice_transcription_worker = None
            self.voice_status_label.setText(f"Transcription could not start: {error}")
            QMessageBox.warning(self, "Transcription could not start", str(error))
            self.update_voice_capture_controls()

    def _voice_transcription_completed(self, transcript: str) -> None:
        self.voice_transcription_thread = None
        self.voice_transcription_worker = None
        self.voice_transcript_editor.setPlainText(transcript)
        self.voice_status_label.setText("Transcription complete. Review or edit it before saving.")
        self.update_voice_capture_controls()

    def _voice_transcription_failed(self, message: str) -> None:
        self.logger.error("Local voice transcription failed: %s", message)
        self.voice_transcription_thread = None
        self.voice_transcription_worker = None
        self.voice_status_label.setText(f"Transcription failed: {message}")
        QMessageBox.warning(self, "Transcription failed", message)
        self.update_voice_capture_controls()

    def save_voice_note(self) -> bool:
        if self.voice_is_recording:
            self.stop_voice_recording()
        if not self.engine or self.voice_audio_path is None:
            return False
        try:
            note = save_voice_capture(
                self.engine,
                self.voice_audio_path,
                self.voice_title_input.text(),
                self.voice_transcript_editor.toPlainText(),
            )
        except (OSError, RuntimeError, ValueError) as error:
            self.logger.exception("Unable to save voice note")
            QMessageBox.warning(self, "Unable to save voice note", str(error))
            return False
        self.logger.info("Saved voice note %s", note.path)
        self._clear_pending_voice_capture()
        self.refresh_project()
        self.voice_status_label.setText("Voice note saved to Inbox.")
        self.update_voice_capture_controls()
        return True

    def discard_voice_capture(self) -> None:
        if self.voice_is_recording:
            self._stop_voice_audio()
        self._clear_pending_voice_capture()
        self.voice_status_label.setText("Voice note discarded.")
        self.update_voice_capture_controls()

    def _clear_pending_voice_capture(self) -> None:
        if self.voice_is_recording:
            self._stop_voice_audio()
        self._close_voice_wave_writer()
        self.voice_audio_path = None
        if self.voice_temporary_directory is not None:
            try:
                self.voice_temporary_directory.cleanup()
            except OSError as error:
                self.logger.exception("Unable to remove temporary voice recording")
                QMessageBox.warning(
                    self,
                    "Temporary recording cleanup failed",
                    str(error),
                )
            self.voice_temporary_directory = None
        self.voice_transcript_editor.clear()
        self.voice_title_input.clear()

    def update_voice_capture_controls(self, *_args) -> None:
        if not hasattr(self, "voice_record_button"):
            return
        transcribing = self.voice_transcription_thread is not None
        pending = self.voice_audio_path is not None
        model_path = self.voice_model_path_input.text().strip()
        self.voice_record_button.setEnabled(
            self.engine is not None
            and not self.voice_is_recording
            and not pending
            and not transcribing
        )
        self.voice_stop_button.setEnabled(self.voice_is_recording)
        self.voice_transcribe_button.setEnabled(
            pending
            and not self.voice_is_recording
            and not transcribing
            and bool(model_path)
            and Path(model_path).is_dir()
        )
        self.voice_save_button.setEnabled(
            pending
            and not self.voice_is_recording
            and not transcribing
            and bool(self.voice_title_input.text().strip())
            and self.engine is not None
        )
        self.voice_discard_button.setEnabled(pending and not transcribing)
        self.voice_model_button.setEnabled(not self.voice_is_recording and not transcribing)

    def _confirm_pending_voice_capture(self) -> bool:
        if self.voice_transcription_thread is not None:
            QMessageBox.information(
                self,
                "Transcription in progress",
                "Wait for local transcription to finish before closing or switching projects.",
            )
            return False
        if self.voice_is_recording:
            self.stop_voice_recording()
        if self.voice_audio_path is None:
            return True
        choice = QMessageBox.question(
            self,
            "Voice note not saved",
            "Save this recording to Inbox before continuing?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if choice == QMessageBox.StandardButton.Save:
            return self.save_voice_note()
        if choice == QMessageBox.StandardButton.Discard:
            self.discard_voice_capture()
            return True
        return False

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
        self.open_project_instance(project.root, remember_recent=True)

    def create_starter_project(self) -> None:
        parent = QFileDialog.getExistingDirectory(
            self,
            "Choose a parent folder for the starter project",
        )
        if not parent:
            return
        name, accepted = QFileDialog.getSaveFileName(
            self,
            "Create starter project folder",
            str(Path(parent) / "Starter Novel"),
            "All files (*)",
        )
        if not accepted:
            return
        try:
            project = StoryEngine.create_starter_project(
                Path(name),
                name=Path(name).name,
            )
        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Unable to create starter project",
                str(error),
            )
            return
        self.open_project_instance(project.root, remember_recent=True)
        QMessageBox.information(
            self,
            "Starter Project",
            "The sample includes Mara, Dawn Harbor, The Missing Lantern, "
            "and two scenes. Open the Timeline and Character Dashboard to "
            "explore the example.",
        )

    def create_project_backup(self) -> None:
        if not self.engine:
            QMessageBox.information(
                self,
                "Project required",
                "Create or open a project first.",
            )
            return
        if self.editor_dirty:
            self.save_current()
            if self.editor_dirty:
                return
        destination = QFileDialog.getExistingDirectory(
            self,
            "Choose a folder for the project backup",
            str(self.engine.project.root.parent),
        )
        if not destination:
            return
        try:
            backup_path = self.engine.create_backup(Path(destination))
        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Unable to create backup",
                str(error),
            )
            return
        QMessageBox.information(
            self,
            "Backup created",
            f"Saved project backup:\n{backup_path}",
        )

    def restore_project_backup(self) -> None:
        if not self.engine:
            QMessageBox.information(
                self,
                "Project required",
                "Create or open a project first.",
            )
            return
        if self.editor_dirty:
            self.save_current()
            if self.editor_dirty:
                return
        backup_path, accepted = QFileDialog.getOpenFileName(
            self,
            "Restore from Storyteller backup",
            str(self.engine.project.root.parent),
            "Storyteller backups (*.zip)",
        )
        if not accepted:
            return
        choice = QMessageBox.question(
            self,
            "Restore project backup?",
            "Restore the selected backup? A safety backup of the current project "
            "will be created first.",
            QMessageBox.StandardButton.Ok
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if choice != QMessageBox.StandardButton.Ok:
            return
        try:
            safety_backup = self.engine.restore_backup(Path(backup_path))
            self.refresh_project()
        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Unable to restore backup",
                str(error),
            )
            return
        QMessageBox.information(
            self,
            "Backup restored",
            f"Project files restored. Safety backup:\n{safety_backup}",
        )

    def open_project(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Open Storyteller project")
        if folder:
            self.open_project_instance(Path(folder), remember_recent=True)

    def open_project_instance(self, root: Path, remember_recent: bool = False) -> None:
        if self.editor_dirty:
            self.save_current()
            if self.editor_dirty:
                return
        if self.review_notes_dirty and not self.save_review_notes():
            return
        if not self._confirm_pending_voice_capture():
            if self.editor_dirty:
                self.autosave_timer.start()
            if self.review_notes_dirty:
                self.review_autosave_timer.start()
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
        if remember_recent:
            self._remember_recent_project(project.root)
        self.project_label.setText(project.name)
        self.close_project_action.setEnabled(True)
        self.editor_tabs.setTabEnabled(3, True)
        self.editor_tabs.setTabEnabled(4, True)
        self.editor_tabs.setTabEnabled(5, True)
        self.editor_tabs.setTabEnabled(6, True)  # Enable Media tab
        self.editor_tabs.setTabEnabled(7, True)
        self.editor_tabs.setTabEnabled(8, True)
        self.editor_tabs.setTabEnabled(9, True)
        self.editor_tabs.setTabEnabled(10, True)
        self.update_voice_capture_controls()
        
        # Initialize media manager and browser
        self.media_manager = MediaManager(self.engine)
        self._setup_media_browser()
        
        self.watcher = ProjectFileWatcher(root, self.change_signal.changed.emit)
        self.watcher.start()
        self.refresh_project()

    def refresh_recent_projects(self) -> None:
        recent_values = self.app_settings.get("recent_projects", [])
        recent_paths: list[Path] = []
        if isinstance(recent_values, list):
            for value in recent_values:
                if not isinstance(value, str) or not value.strip():
                    continue
                try:
                    root = Path(value).expanduser().resolve()
                except (OSError, RuntimeError):
                    continue
                if (
                    root.is_dir()
                    and (root / "storyteller.json").is_file()
                    and root not in recent_paths
                ):
                    recent_paths.append(root)

        self.recent_projects_menu.clear()
        if not recent_paths:
            empty_action = self.recent_projects_menu.addAction("No recent projects")
            empty_action.setEnabled(False)
            return
        for root in recent_paths[:MAX_RECENT_PROJECTS]:
            action = self.recent_projects_menu.addAction(
                f"{root.name} - {root.parent}"
            )
            action.setData(str(root))
            action.triggered.connect(
                lambda _checked=False, path=str(root): self.open_recent_project(path)
            )

    def open_recent_project(self, path_value: str | None) -> None:
        if not isinstance(path_value, str) or not path_value:
            return
        self.open_project_instance(Path(path_value), remember_recent=True)

    def _remember_recent_project(self, root: Path) -> None:
        root = root.expanduser().resolve()
        settings = load_settings()
        recent_values = settings.get("recent_projects", [])
        recent_paths: list[str] = []
        if isinstance(recent_values, list):
            for value in recent_values:
                if not isinstance(value, str) or not value.strip():
                    continue
                try:
                    previous_path = Path(value).expanduser().resolve()
                except (OSError, RuntimeError):
                    continue
                if (
                    not previous_path.is_dir()
                    or not (previous_path / "storyteller.json").is_file()
                ):
                    continue
                previous = str(previous_path)
                if previous != str(root) and previous not in recent_paths:
                    recent_paths.append(previous)

        settings["recent_projects"] = [
            str(root),
            *recent_paths[: MAX_RECENT_PROJECTS - 1],
        ]
        self.app_settings = settings
        if not save_settings(settings):
            self.logger.error("Could not save recent project settings")
        self.refresh_recent_projects()

    def close_project(self) -> None:
        if not self.engine:
            return
        self.autosave_timer.stop()
        if self.editor_dirty:
            self.save_current()
            if self.editor_dirty:
                self.autosave_timer.start()
                return
        self.review_autosave_timer.stop()
        if self.review_notes_dirty and not self.save_review_notes():
            self.review_autosave_timer.start()
            return
        if not self._confirm_pending_voice_capture():
            if self.editor_dirty:
                self.autosave_timer.start()
            if self.review_notes_dirty:
                self.review_autosave_timer.start()
            return

        if self.watcher:
            self.watcher.stop()
        self.watcher = None
        
        # Clean up media manager and browser
        self.media_manager = None
        self.media_browser = None
        
        engine = self.engine
        try:
            engine.save_all_entities()
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to save project before closing")
            QMessageBox.warning(
                self,
                "Unable to save project",
                f"The project could not be fully saved, so it remains open.\n\n{error}",
            )
            return
        self.engine = None
        engine.close()
        self.clear_live_spelling()

        self.current_entity = None
        self.loaded_entity_signature = None
        self.editor_dirty = False
        self.review_scene = None
        self.review_notes_signature = None
        self.review_notes_dirty = False
        self.loading_review_notes = True
        self.review_notes_editor.clear()
        self.review_notes_status.clear()
        self.loading_review_notes = False
        self.review_scene_selector.clear()
        self.review_scene_summary.setText("Open a project to review its scenes.")
        self.review_scene_warnings.clear()
        self.review_scene_text.clear()
        self.review_previous_button.setEnabled(False)
        self.review_next_button.setEnabled(False)

        self.project_navigator.clear()
        self.project_navigator.project_root = None
        self.project_navigator.setHeaderLabel("Project")
        self.project_navigator.setDragEnabled(False)
        self.search_input.clear()
        self.timeline_table.setRowCount(0)
        self.timeline_graphic.clear_timeline()
        self.timeline_warnings.setText("Open a project to view its timeline.")
        self.select_entity(None)
        self.invalidate_analysis_preview()
        self.project_label.setText("No project open")
        self.save_status_label.clear()
        self.close_project_action.setEnabled(False)
        for index in range(3, 6):
            self.editor_tabs.setTabEnabled(index, False)
        self.editor_tabs.setTabEnabled(7, False)
        self.editor_tabs.setTabEnabled(9, False)
        self.editor_tabs.setTabEnabled(10, False)
        self.refresh_story_wiki()
        self.refresh_statistics()
        self.update_voice_capture_controls()
        self.logger.info("Closed project %s", engine.project.root)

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

        self.loading_editor = True
        try:
            self.refresh_metadata_controls()
            self.display_project(self.search_input.text())
            self.refresh_timeline()
            self.refresh_plotline_arcs()
            self.refresh_review_workspace()
            self.refresh_statistics()
            self.refresh_story_wiki()
            self.invalidate_analysis_preview()
        finally:
            self.loading_editor = False
            self.refreshing_project = False

    def refresh_metadata_controls(self) -> None:
        if not self.engine:
            return

        entity_types = self.available_entity_types()
        current_type = self.type_input.currentText()
        self.type_input.clear()
        self.type_input.addItems(entity_types)
        if current_type in entity_types:
            self.type_input.setCurrentText(current_type)
        elif current_type:
            self.type_input.setCurrentText(
                "note"
                if "note" in entity_types
                else entity_types[0]
            )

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
        self.refresh_character_dashboard_selector(
            str(self.current_entity.path)
            if (
                self.current_entity is not None
                and self.current_entity.type.strip().casefold() in {
                    "character",
                    "characters",
                }
            )
            else None
        )
        self.refresh_character_progression_selector(
            str(self.current_entity.path)
            if (
                self.current_entity is not None
                and self.current_entity.type.strip().casefold() in {
                    "character",
                    "characters",
                }
            )
            else None
        )
        self.refresh_relationship_explorer_selector(
            str(self.current_entity.path) if self.current_entity is not None else None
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
        return list(PRESET_ENTITY_TYPES)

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
                scene.time_of_day,
                str(scene.scene_order) if scene.scene_order is not None else "",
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
        self.timeline_graphic.set_report(report)

        warning_parts = []
        if report.gaps:
            ranges = [
                (
                    str(int(start))
                    if start.is_integer() and end.is_integer() and start == end
                    else (
                        f"{int(start)}-{int(end)}"
                        if start.is_integer() and end.is_integer()
                        else f"{start:g}-{end:g}"
                    )
                )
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

    def import_dropped_media(self, source_path: str) -> None:
        if not self.engine:
            return
        source = Path(source_path)
        try:
            if self.media_manager is None:
                self.media_manager = MediaManager(self.engine)
            imported = self.media_manager.import_media(source)
        except (OSError, ValueError, RuntimeError) as error:
            self.logger.exception("Unable to import dropped media")
            QMessageBox.warning(self, "Unable to import media", str(error))
            return
        self.refresh_project()
        if self.media_browser is not None:
            self.media_browser._refresh_media_list()
        self.project_navigator.select_path(imported.path)

    def select_media(self, media_path: str) -> None:
        if not self.engine:
            return
        path = Path(media_path)
        if not path.is_absolute():
            path = self.engine.project.root / path
        if not path.is_file():
            return
        self.current_media_path = path.resolve()

        self.current_entity = None
        self.loaded_entity_signature = None
        self.editor_dirty = False
        self.metadata_row_widget.setHidden(True)
        self.save_editor_button.setHidden(True)
        self.scene_fields.setHidden(True)
        self.description_fields.setHidden(True)
        self.description_input.clear()
        self.body_editor.clear()
        self.body_editor.setHidden(True)
        self.body_label.setHidden(True)
        self.media_preview_scroll.setHidden(False)

        if path.suffix.casefold() in MEDIA_TYPES["image"]:
            pixmap = QPixmap(str(path))
            if pixmap.isNull():
                self.current_media_pixmap = None
                self.media_preview_label.setPixmap(QPixmap())
                self.media_preview_label.setText("Unable to preview this image.")
            else:
                self.current_media_pixmap = pixmap
                self.media_preview_label.setPixmap(pixmap)
                self.media_preview_label.setText("")
                QTimer.singleShot(0, self._refresh_media_preview_pixmap)
        else:
            self.media_preview_label.setPixmap(QPixmap())
            self.media_preview_label.setText(
                f"{path.suffix.upper().lstrip('.') or 'Media'} file\n\n{path.name}"
            )

        if path.suffix.casefold() in MEDIA_TYPES["image"]:
            self.media_preview_controls_widget.setHidden(False)
            images = self._project_media_paths("image")
            if path.resolve() in images:
                index = images.index(path.resolve())
                self.media_preview_position_label.setText(
                    f"{index + 1} of {len(images)}"
                )
            else:
                self.media_preview_position_label.setText("")
            self.media_preview_previous_button.setEnabled(index > 0 if path.resolve() in images else False)
            self.media_preview_next_button.setEnabled(
                index + 1 < len(images) if path.resolve() in images else False
            )
        else:
            self.media_preview_controls_widget.setHidden(True)

    def _project_media_paths(self, category: str) -> list[Path]:
        if not self.engine:
            return []
        extensions = MEDIA_TYPES.get(category, set())
        return sorted(
            (
                path.resolve()
                for path in self.engine.project.root.rglob("*")
                if path.is_file()
                and path.suffix.casefold() in extensions
                and ".storyteller" not in path.parts
            ),
            key=lambda path: path.as_posix().casefold(),
        )

    def _refresh_media_preview_pixmap(self) -> None:
        if (
            self.current_media_pixmap is None
            or self.media_preview_scroll.isHidden()
        ):
            return
        viewport = self.media_preview_scroll.viewport().size()
        if viewport.width() < 20 or viewport.height() < 20:
            QTimer.singleShot(50, self._refresh_media_preview_pixmap)
            return
        scaled = self.current_media_pixmap.scaled(
            max(viewport.width() - 20, 20),
            max(viewport.height() - 20, 20),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.media_preview_label.setPixmap(scaled)
        self.media_preview_label.setText("")

    def navigate_media_preview(self, offset: int) -> None:
        if self.current_media_path is None:
            return
        images = self._project_media_paths("image")
        if self.current_media_path not in images:
            return
        index = images.index(self.current_media_path)
        destination = index + offset
        if 0 <= destination < len(images):
            self.project_navigator.select_path(images[destination])

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.stop_read_aloud()
            if self.focus_overlay.isVisible():
                self.exit_focus_mode()
            event.accept()
            return
        if event.key() == Qt.Key.Key_N and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            self.create_scene_quick()
            event.accept()
            return
        if self.current_media_path is not None and not event.modifiers():
            if event.key() == Qt.Key.Key_Left:
                self.navigate_media_preview(-1)
                event.accept()
                return
            if event.key() == Qt.Key.Key_Right:
                self.navigate_media_preview(1)
                event.accept()
                return
        super().keyPressEvent(event)

    def _populate_read_aloud_voice_options(self, *_args) -> None:
        engine = self.read_aloud_engine_input.currentData()
        self.read_aloud_voice_input.blockSignals(True)
        self.read_aloud_voice_input.clear()
        if engine == "piper":
            saved_voice = str(
                self.app_settings.get(
                    "piper_voice",
                    DEFAULT_PIPER_VOICE,
                )
            ).strip()
            for voice_id, details in PIPER_VOICES.items():
                label = f'{details["name"]} ({details["gender"]})'
                if details.get("optional"):
                    label += " — download on use"
                self.read_aloud_voice_input.addItem(label, voice_id)
            index = self.read_aloud_voice_input.findData(saved_voice)
            self.read_aloud_voice_input.setCurrentIndex(
                index if index >= 0 else 0
            )
        else:
            if self.text_to_speech is None:
                self.text_to_speech = QTextToSpeech(self)
            self._populate_read_aloud_voices()
        self.read_aloud_voice_input.blockSignals(False)

    def start_read_aloud(self) -> None:
        text = self.body_editor.toPlainText().strip()
        if not text:
            self.read_aloud_status.setText("There is no text to read.")
            return
        engine = self.read_aloud_engine_input.currentData()
        if engine == "piper":
            self._start_piper_read_aloud(text)
            return
        self._start_windows_read_aloud(text)

    def _start_windows_read_aloud(self, text: str) -> None:
        try:
            if self.text_to_speech is None:
                self.text_to_speech = QTextToSpeech(self)
                self._populate_read_aloud_voices()
            selected_voice = self.read_aloud_voice_input.currentData()
            if selected_voice is not None:
                self.text_to_speech.setVoice(selected_voice)
            self.text_to_speech.stop()
            self.text_to_speech.say(text)
            self.read_aloud_status.setText(
                "Read Aloud may take a moment to start..."
            )
            self.stop_read_aloud_button.setEnabled(True)
        except (RuntimeError, OSError) as error:
            self.logger.warning("Could not start read aloud: %s", error)
            self.read_aloud_status.setText(
                "Read aloud is unavailable on this Windows device."
            )
            self.stop_read_aloud_button.setEnabled(False)

    def _start_piper_read_aloud(self, text: str) -> None:
        if self.piper_thread and self.piper_thread.is_alive():
            return
        self.piper_cancel_requested = False
        if self.piper_player is not None:
            self.piper_player.stop()
        if self.piper_player is None:
            self.piper_audio_output = QAudioOutput(self)
            self.piper_player = QMediaPlayer(self)
            self.piper_player.setAudioOutput(self.piper_audio_output)
            self.piper_player.mediaStatusChanged.connect(
                self._piper_media_status_changed
            )
        output_path = (
            Path(tempfile.gettempdir())
            / "The Storyteller Assistant"
            / f"read-aloud-{uuid.uuid4().hex}.wav"
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.read_aloud_status.setText(
            "Preparing the local Piper voice..."
        )
        self.stop_read_aloud_button.setEnabled(True)
        voice_id = self.read_aloud_voice_input.currentData()
        self.piper_worker = PiperWorker(
            text,
            output_path,
            str(voice_id or DEFAULT_PIPER_VOICE),
        )
        self.piper_worker.completed.connect(self._piper_synthesis_completed)
        self.piper_worker.failed.connect(self._piper_synthesis_failed)
        self.piper_thread = Thread(
            target=self.piper_worker.run,
            name="storyteller-piper-read-aloud",
            daemon=True,
        )
        self.piper_thread.start()

    def _piper_synthesis_completed(self, path: str) -> None:
        if self.piper_player is None:
            return
        if self.piper_cancel_requested:
            self.read_aloud_status.setText("")
            self.stop_read_aloud_button.setEnabled(False)
            return
        self.piper_player.setSource(QUrl.fromLocalFile(path))
        self.piper_player.play()
        self.read_aloud_status.setText("Reading with the local Piper voice.")
        self.stop_read_aloud_button.setEnabled(True)

    def _piper_synthesis_failed(self, message: str) -> None:
        self.read_aloud_status.setText(message)
        self.stop_read_aloud_button.setEnabled(False)
        self.logger.warning("Piper read aloud failed: %s", message)

    def stop_read_aloud(self) -> None:
        self.piper_cancel_requested = True
        if self.text_to_speech is not None:
            self.text_to_speech.stop()
        if self.piper_player is not None:
            self.piper_player.stop()
        self.read_aloud_status.setText("")
        self.stop_read_aloud_button.setEnabled(False)

    def _piper_media_status_changed(self, status) -> None:
        if status in (
            QMediaPlayer.MediaStatus.EndOfMedia,
            QMediaPlayer.MediaStatus.InvalidMedia,
            QMediaPlayer.MediaStatus.NoMedia,
        ):
            self.stop_read_aloud_button.setEnabled(False)
            if status == QMediaPlayer.MediaStatus.EndOfMedia:
                self.read_aloud_status.setText("")

    def _populate_read_aloud_voices(self) -> None:
        if self.text_to_speech is None:
            return
        try:
            voices = self.text_to_speech.availableVoices()
        except (AttributeError, RuntimeError):
            voices = []
        self.read_aloud_voice_input.blockSignals(True)
        self.read_aloud_voice_input.clear()
        for voice in voices:
            name_attribute = getattr(voice, "name", "")
            name = str(name_attribute() if callable(name_attribute) else name_attribute)
            if not name:
                name = "Windows voice"
            self.read_aloud_voice_input.addItem(name, voice)
        if not voices:
            self.read_aloud_voice_input.addItem("System default")
        self.read_aloud_voice_input.blockSignals(False)

    def open_piper_voice_samples(self) -> None:
        url = "https://rhasspy.github.io/piper-samples/"
        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.information(
                self,
                "Piper Voices",
                f"Open this address to listen to more Piper voices:\n\n{url}",
            )

    def change_read_aloud_voice(self, index: int) -> None:
        if index < 0:
            return
        voice = self.read_aloud_voice_input.itemData(index)
        if self.read_aloud_engine_input.currentData() == "piper":
            if voice is not None:
                self.app_settings["piper_voice"] = str(voice)
                save_settings(self.app_settings)
        elif self.text_to_speech is not None and voice is not None:
            self.text_to_speech.setVoice(voice)

    def _show_folder_stream(self, folder: Path) -> None:
        if not self.engine:
            return

        self.stop_read_aloud()
        folder = folder.resolve()
        entities = []
        for entity in self.engine.entities:
            try:
                entity.path.resolve().relative_to(folder)
            except ValueError:
                continue
            entities.append(entity)

        def folder_sort_key(entity: StoryEntity) -> tuple:
            if entity.type.strip().casefold() in {"scene", "scenes"}:
                try:
                    story_day = float(entity.metadata.get("story_day", 0) or 0)
                except (TypeError, ValueError):
                    story_day = 0
                try:
                    scene_order = int(entity.metadata.get("scene_order", 0) or 0)
                except (TypeError, ValueError):
                    scene_order = 0
                return (0, story_day, scene_order, entity.title.casefold())

            try:
                sort_order = int(entity.metadata.get("sort_order", 0) or 0)
            except (TypeError, ValueError):
                sort_order = 0
            return (1, sort_order, 0, entity.title.casefold())

        entities.sort(key=folder_sort_key)
        sections = []
        for entity in entities:
            body = entity.body.strip()
            section = f"{entity.title.strip() or 'Untitled'}\n"
            if body:
                section += f"\n{body}"
            sections.append(section)

        self.current_entity = None
        self.current_media_path = None
        self.current_media_pixmap = None
        self.loaded_entity_signature = None
        self.editor_dirty = False
        self.metadata_row_widget.setHidden(True)
        self.scene_fields.setHidden(True)
        self.description_fields.setHidden(True)
        self.save_editor_button.setHidden(True)
        self.media_preview_scroll.setHidden(True)
        self.media_preview_controls_widget.setHidden(True)
        self.body_label.setHidden(False)
        self.body_label.setText(f"Reading folder: {folder.name}")
        self.body_editor.setHidden(False)
        self.body_editor.setReadOnly(True)
        self.read_aloud_widget.setHidden(False)
        self.read_aloud_button.setEnabled(True)
        self.loading_editor = True
        try:
            self.body_editor.setPlainText(
                "\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n".join(sections)
                if sections
                else f"No Markdown content is currently in {folder.name}."
            )
        finally:
            self.loading_editor = False
        self.editor_tabs.setCurrentIndex(0)
        self.invalidate_analysis_preview()

    def select_entity(self, path: Path | None) -> None:
        if path is None or not self.engine:
            self.stop_read_aloud()
            self.current_entity = None
            self.current_media_path = None
            self.current_media_pixmap = None
            self.metadata_row_widget.setHidden(False)
            self.save_editor_button.setHidden(False)
            self.body_label.setHidden(False)
            self.media_preview_scroll.setHidden(True)
            self.read_aloud_widget.setHidden(True)
            self.media_preview_controls_widget.setHidden(True)
            self.invalidate_analysis_preview()
            self.title_input.clear()
            self.type_input.setCurrentIndex(0)
            self.status_input.setCurrentIndex(0)
            self.pov_input.setCurrentText("")
            self.story_day_input.clear()
            self.scene_order_input.clear()
            self.time_of_day_input.clear()
            self.characters_input.set_options([], [])
            self.locations_input.set_options([], [])
            self.plotlines_input.set_options([], [])
            self.description_input.clear()
            self.description_input.setEnabled(False)
            self.scene_fields.setHidden(False)
            self.description_fields.setHidden(True)
            self.body_label.setText("Content")
            self.body_editor.clear()
            self.body_editor.setHidden(False)
            self.media_preview_scroll.setHidden(True)
            self.refresh_character_dashboard_selector()
            self.refresh_character_progression_selector()
            self.refresh_relationship_explorer_selector()
            return
        if path.is_dir():
            self._show_folder_stream(path)
            return
        if path.suffix.casefold() in {
            extension
            for extensions in MEDIA_TYPES.values()
            for extension in extensions
        }:
            self.select_media(str(path))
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
        self.open_timeline_scene_path(str(item.data(Qt.ItemDataRole.UserRole)))

    def open_timeline_scene_path(self, path_value: str) -> None:
        if not self.engine:
            return
        path = Path(path_value)
        entity = next((item for item in self.engine.entities if item.path == path), None)
        if entity is not None:
            self.load_entity(entity)
            self.editor_tabs.setCurrentIndex(0)

    def load_entity(self, entity: StoryEntity) -> None:
        self.stop_read_aloud()
        self.loading_editor = True
        self.current_entity = entity
        self.current_media_path = None
        self.current_media_pixmap = None
        self.metadata_row_widget.setHidden(False)
        self.save_editor_button.setHidden(False)
        self.body_label.setHidden(False)
        self.read_aloud_widget.setHidden(False)
        self.read_aloud_button.setEnabled(True)
        self.body_editor.setReadOnly(False)
        self.media_preview_scroll.setHidden(True)
        self.media_preview_controls_widget.setHidden(True)
        self.invalidate_analysis_preview()
        self.title_input.setText(entity.title)
        displayed_type = (
            entity.type.strip().casefold()
            if entity.type.strip().casefold() in PRESET_ENTITY_TYPES
            else "note"
        )
        self.type_input.setCurrentText(displayed_type)
        self.status_input.setCurrentText(str(entity.metadata.get("status", "draft")))
        self.pov_input.setCurrentText(str(entity.metadata.get("pov", "")))
        self.story_day_input.setText(str(entity.metadata.get("story_day", "")))
        self.scene_order_input.setText(str(entity.metadata.get("scene_order", "")))
        self.time_of_day_input.setText(str(entity.metadata.get("time_of_day", "")))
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
        self.body_editor.setHidden(False)
        self.media_preview_scroll.setHidden(True)
        self.body_editor.setPlainText(entity.body)
        self.update_editor_for_type(entity.type)
        self.refresh_character_dashboard_selector(
            str(entity.path) if is_character else None
        )
        self.refresh_character_progression_selector(
            str(entity.path) if is_character else None
        )
        self.refresh_relationship_explorer_selector(str(entity.path))
        self.editor_tabs.setTabEnabled(3, True)
        self.loaded_entity_signature = self._file_signature(entity.path)
        self.editor_dirty = False
        self.save_status_label.setText("")
        self.loading_editor = False
        self.refresh_statistics()

    def refresh_plotline_arcs(self) -> None:
        if not self.engine:
            self.plotline_arcs_table.setRowCount(0)
            self.editor_tabs.setTabEnabled(11, False)
            return
        report = self.engine.plotline_arcs()
        self.plotline_arcs_table.setRowCount(len(report.lanes))
        for row, lane in enumerate(report.lanes):
            status = str(lane.plotline.metadata.get("arc_status", "") or "No status")
            scene_names = ", ".join(scene.title for scene in lane.scenes) or "No scenes"
            beat_names = ", ".join(
                f"{scene.title}: {beat}"
                for scene, beat in lane.beats
            ) or "No beats"
            milestone_names = ", ".join(lane.milestones) or "Optional"
            values = (
                lane.plotline.title,
                status,
                scene_names,
                beat_names,
                milestone_names,
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(
                        Qt.ItemDataRole.UserRole,
                        str(lane.plotline.path),
                    )
                self.plotline_arcs_table.setItem(row, column, item)
        self.editor_tabs.setTabEnabled(11, bool(report.lanes))
        self.filter_plotline_arcs()

    def filter_plotline_arcs(self, _text: str = "") -> None:
        query = self.plotline_arc_filter_input.text().strip().casefold()
        for row in range(self.plotline_arcs_table.rowCount()):
            visible = not query
            if query:
                for column in range(self.plotline_arcs_table.columnCount()):
                    item = self.plotline_arcs_table.item(row, column)
                    if item is not None and query in item.text().casefold():
                        visible = True
                        break
            self.plotline_arcs_table.setRowHidden(row, not visible)

    def open_plotline_arc_row(self, row: int, _column: int) -> None:
        item = self.plotline_arcs_table.item(row, 0)
        if item is None or not self.engine:
            return
        path = Path(item.data(Qt.ItemDataRole.UserRole))
        plotline = next(
            (entity for entity in self.engine.entities if entity.path == path),
            None,
        )
        if plotline is not None:
            self.load_entity(plotline)
            self.editor_tabs.setCurrentIndex(0)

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
            "magic system": "Magic system summary",
            "progression": "Progression summary",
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
            "magic system": "Magic system notes",
            "progression": "Progression table notes",
            "research": "Research notes",
            "inbox": "Inbox note",
            "asset": "Asset notes",
        }
        self.body_label.setText(body_labels.get(normalized_type, "Content"))

    def clear_character_dashboard(self) -> None:
        self.character_dashboard_title.setText("Select a character to view their dashboard.")
        self.character_dashboard_description.clear()
        self.character_dashboard_biography.clear()
        self.character_dashboard_appearances.clear()
        self.character_dashboard_locations.clear()
        self.character_dashboard_plotlines.clear()
        self.character_dashboard_table.setRowCount(0)

    def refresh_character_dashboard_selector(
        self,
        preferred_path: str | None = None,
    ) -> None:
        if not self.engine:
            self.character_dashboard_selector.blockSignals(True)
            self.character_dashboard_selector.clear()
            self.character_dashboard_selector.setEnabled(False)
            self.character_dashboard_selector.blockSignals(False)
            self.editor_tabs.setTabEnabled(1, False)
            self.clear_character_dashboard()
            return

        characters = sorted(
            (
                item
                for item in self.engine.entities
                if item.type.strip().casefold().rstrip("s") == "character"
            ),
            key=lambda item: (item.title.casefold(), str(item.path).casefold()),
        )
        selected_path = preferred_path or self.character_dashboard_selector.currentData()
        self.character_dashboard_selector.blockSignals(True)
        self.character_dashboard_selector.clear()
        for character in characters:
            self.character_dashboard_selector.addItem(
                character.title,
                str(character.path),
            )
        if selected_path:
            index = self.character_dashboard_selector.findData(str(selected_path))
            if index >= 0:
                self.character_dashboard_selector.setCurrentIndex(index)
        elif characters:
            self.character_dashboard_selector.setCurrentIndex(0)
        self.character_dashboard_selector.setEnabled(bool(characters))
        self.character_dashboard_selector.blockSignals(False)

        self.editor_tabs.setTabEnabled(1, bool(characters))
        if characters:
            self.display_selected_character_dashboard(
                self.character_dashboard_selector.currentIndex()
            )
        else:
            self.clear_character_dashboard()

    def display_selected_character_dashboard(self, index: int) -> None:
        if not self.engine or index < 0:
            self.clear_character_dashboard()
            return
        path = self.character_dashboard_selector.itemData(index)
        if not isinstance(path, str):
            self.clear_character_dashboard()
            return
        character = next(
            (
                item
                for item in self.engine.entities
                if str(item.path) == path
                and item.type.strip().casefold().rstrip("s") == "character"
            ),
            None,
        )
        if character is None:
            self.clear_character_dashboard()
            return
        self.refresh_character_dashboard(character)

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
        self.refresh_character_progression(character)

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

    def refresh_character_progression(self, character: StoryEntity) -> None:
        if not self.engine:
            return
        progression = self.engine.character_progression(character)
        self.progression_status_label.setText(
            f"{len(progression.rows)} progression row(s) loaded. "
            "Double-click a cell to edit."
        )
        self._progression_character_path = str(character.path)
        self._progression_columns = [
            {"key": column.key, "label": column.label, "type": column.value_type}
            for column in progression.columns
        ]
        headers = [
            *[column["label"] for column in self._progression_columns],
            "Event",
            "Story Day",
            "Scene",
            "Reason",
        ]
        keys = [
            *[column["key"] for column in self._progression_columns],
            "__title",
            "__story_day",
            "__scene",
            "__reason",
        ]
        self.character_progression_table.setColumnCount(len(headers))
        self.character_progression_table.setHorizontalHeaderLabels(headers)
        for column, (header, key) in enumerate(zip(headers, keys)):
            item = self.character_progression_table.horizontalHeaderItem(column)
            if item is not None:
                item.setData(Qt.ItemDataRole.UserRole, key)
        self.character_progression_table.horizontalHeader().setStretchLastSection(True)
        self.character_progression_table.setRowCount(len(progression.rows))
        for row, progression_row in enumerate(progression.rows):
            values = {
                "__title": progression_row.title,
                "__story_day": progression_row.story_day,
                "__scene": progression_row.scene,
                "__reason": progression_row.reason,
                **progression_row.values,
            }
            for column, key in enumerate(keys):
                self.character_progression_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(values.get(key, "")),
                )
        for button in (
            self.progression_add_column_button,
            self.progression_rename_column_button,
            self.progression_hide_column_button,
            self.progression_remove_column_button,
            self.progression_add_row_button,
            self.progression_save_button,
        ):
            button.setEnabled(True)
        self.filter_character_progression()

    def add_progression_column(self) -> None:
        if not hasattr(self, "_progression_columns"):
            return
        label, accepted = QInputDialog.getText(
            self,
            "Add progression column",
            "Column name:",
        )
        label = label.strip()
        if not accepted or not label:
            return
        value_type, accepted = QInputDialog.getItem(
            self,
            "Column type",
            "Value type:",
            ["text", "number", "rank", "date", "scene"],
            0,
            False,
        )
        if not accepted:
            return
        existing = {column["key"] for column in self._progression_columns}
        key = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_") or "column"
        original = key
        suffix = 2
        while key in existing:
            key = f"{original}_{suffix}"
            suffix += 1
        self._progression_columns.append(
            {"key": key, "label": label, "type": value_type}
        )
        self._reload_progression_table_from_controls()

    def rename_progression_column(self) -> None:
        column = self.character_progression_table.currentColumn()
        if column < 0:
            return
        header = self.character_progression_table.horizontalHeaderItem(column)
        if header is None:
            return
        key = header.data(Qt.ItemDataRole.UserRole)
        if not isinstance(key, str) or key.startswith("__"):
            return
        label, accepted = QInputDialog.getText(
            self,
            "Rename progression column",
            "New column name:",
            text=header.text(),
        )
        if not accepted or not label.strip():
            return
        for progress_column in self._progression_columns:
            if progress_column["key"] == key:
                progress_column["label"] = label.strip()
                break
        self._reload_progression_table_from_controls()

    def hide_progression_column(self) -> None:
        column = self.character_progression_table.currentColumn()
        if column >= 0:
            self.character_progression_table.setColumnHidden(
                column,
                not self.character_progression_table.isColumnHidden(column),
            )

    def remove_progression_column(self) -> None:
        column = self.character_progression_table.currentColumn()
        if column < 0:
            return
        header = self.character_progression_table.horizontalHeaderItem(column)
        if header is None:
            return
        key = header.data(Qt.ItemDataRole.UserRole)
        if not isinstance(key, str) or key.startswith("__"):
            return
        choice = QMessageBox.question(
            self,
            "Remove progression column",
            f"Remove '{header.text()}' and its values?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        self._progression_columns = [
            item for item in self._progression_columns if item["key"] != key
        ]
        self._reload_progression_table_from_controls()

    def add_progression_row(self) -> None:
        row = self.character_progression_table.rowCount()
        self.character_progression_table.setRowCount(row + 1)
        for column in range(self.character_progression_table.columnCount()):
            self.character_progression_table.setItem(
                row,
                column,
                QTableWidgetItem(""),
            )

    def _reload_progression_table_from_controls(self) -> None:
        if not hasattr(self, "_progression_character_path") or not self.engine:
            return
        character = next(
            (
                entity
                for entity in self.engine.entities
                if str(entity.path) == self._progression_character_path
            ),
            None,
        )
        if character is not None:
            existing_rows: list[dict[str, object]] = []
            for row in range(self.character_progression_table.rowCount()):
                values: dict[str, str] = {}
                for column in range(self.character_progression_table.columnCount()):
                    header = self.character_progression_table.horizontalHeaderItem(column)
                    item = self.character_progression_table.item(row, column)
                    if header is not None:
                        key = header.data(Qt.ItemDataRole.UserRole)
                        if isinstance(key, str):
                            values[key] = item.text().strip() if item is not None else ""
                existing_rows.append(values)
            headers = [
                *[column["label"] for column in self._progression_columns],
                "Event",
                "Story Day",
                "Scene",
                "Reason",
            ]
            keys = [
                *[column["key"] for column in self._progression_columns],
                "__title",
                "__story_day",
                "__scene",
                "__reason",
            ]
            self.character_progression_table.setColumnCount(len(headers))
            self.character_progression_table.setHorizontalHeaderLabels(headers)
            for column, (header, key) in enumerate(zip(headers, keys)):
                item = self.character_progression_table.horizontalHeaderItem(column)
                if item is not None:
                    item.setData(Qt.ItemDataRole.UserRole, key)
            self.character_progression_table.setRowCount(len(existing_rows))
            for row, row_values in enumerate(existing_rows):
                for column, key in enumerate(keys):
                    self.character_progression_table.setItem(
                        row,
                        column,
                        QTableWidgetItem(str(row_values.get(key, ""))),
                    )

    def save_character_progression(self) -> None:
        if not hasattr(self, "_progression_character_path") or not self.engine:
            return
        character = next(
            (
                entity
                for entity in self.engine.entities
                if str(entity.path) == self._progression_character_path
            ),
            None,
        )
        if character is None:
            return
        rows: list[dict[str, object]] = []
        for row in range(self.character_progression_table.rowCount()):
            row_values: dict[str, str] = {}
            for column in range(self.character_progression_table.columnCount()):
                header = self.character_progression_table.horizontalHeaderItem(column)
                item = self.character_progression_table.item(row, column)
                if header is not None:
                    key = header.data(Qt.ItemDataRole.UserRole)
                    if isinstance(key, str):
                        row_values[key] = item.text().strip() if item is not None else ""
            if not any(row_values.values()):
                continue
            rows.append(
                {
                    "title": row_values.get("__title", ""),
                    "story_day": row_values.get("__story_day", ""),
                    "scene": row_values.get("__scene", ""),
                    "reason": row_values.get("__reason", ""),
                    "values": {
                        column["key"]: row_values.get(column["key"], "")
                        for column in self._progression_columns
                    },
                }
            )
        self.engine.save_character_progression(
            character,
            self._progression_columns,
            rows,
        )
        self.refresh_character_progression(character)
        self.progression_status_label.setText(
            f"Saved {len(rows)} progression row(s) to Markdown."
        )

    def filter_character_progression(self, _text: str = "") -> None:
        query = self.progression_filter_input.text().strip().casefold()
        for row in range(self.character_progression_table.rowCount()):
            visible = not query
            if query:
                for column in range(self.character_progression_table.columnCount()):
                    item = self.character_progression_table.item(row, column)
                    if item is not None and query in item.text().casefold():
                        visible = True
                        break
            self.character_progression_table.setRowHidden(row, not visible)

    def refresh_character_progression_selector(
        self,
        preferred_path: str | None = None,
    ) -> None:
        if not self.engine:
            self.progression_character_selector.blockSignals(True)
            self.progression_character_selector.clear()
            self.progression_character_selector.setEnabled(False)
            self.progression_character_selector.blockSignals(False)
            self.editor_tabs.setTabEnabled(2, False)
            self.clear_progression_display()
            return

        characters = sorted(
            (
                item
                for item in self.engine.entities
                if item.type.strip().casefold().rstrip("s") == "character"
            ),
            key=lambda item: (item.title.casefold(), str(item.path).casefold()),
        )
        selected_path = preferred_path or self.progression_character_selector.currentData()
        self.progression_character_selector.blockSignals(True)
        self.progression_character_selector.clear()
        for character in characters:
            self.progression_character_selector.addItem(
                character.title,
                str(character.path),
            )
        if selected_path:
            index = self.progression_character_selector.findData(str(selected_path))
            if index >= 0:
                self.progression_character_selector.setCurrentIndex(index)
        elif characters:
            self.progression_character_selector.setCurrentIndex(0)
        self.progression_character_selector.setEnabled(bool(characters))
        self.progression_character_selector.blockSignals(False)

        self.editor_tabs.setTabEnabled(2, bool(characters))
        if characters:
            self.refresh_character_progression_from_selector(
                self.progression_character_selector.currentIndex()
            )
        else:
            self.clear_progression_display()

    def refresh_character_progression_from_selector(self, index: int) -> None:
        if not self.engine or index < 0:
            self.clear_progression_display()
            return
        path = self.progression_character_selector.itemData(index)
        if not isinstance(path, str):
            self.clear_progression_display()
            return
        character = next(
            (
                item
                for item in self.engine.entities
                if str(item.path) == path
                and item.type.strip().casefold().rstrip("s") == "character"
            ),
            None,
        )
        if character is None:
            self.clear_progression_display()
            return
        self.refresh_character_progression(character)

    def clear_progression_display(self) -> None:
        self.character_progression_table.setRowCount(0)
        self.character_progression_table.setColumnCount(0)
        self.progression_filter_input.clear()
        self.progression_status_label.setText(
            "Select a character to view and edit progression."
        )
        for button in (
            self.progression_add_column_button,
            self.progression_rename_column_button,
            self.progression_hide_column_button,
            self.progression_remove_column_button,
            self.progression_add_row_button,
            self.progression_save_button,
        ):
            button.setEnabled(False)

    def clear_relationship_explorer(self) -> None:
        self.relationship_explorer_title.setText(
            "Select an item to explore its relationships."
        )
        self.relationship_explorer_summary.clear()
        self.relationship_explorer_table.setRowCount(0)

    def refresh_relationship_explorer_selector(
        self,
        preferred_path: str | None = None,
    ) -> None:
        if not self.engine:
            self.relationship_explorer_selector.blockSignals(True)
            self.relationship_explorer_selector.clear()
            self.relationship_explorer_selector.setEnabled(False)
            self.relationship_explorer_selector.blockSignals(False)
            self.editor_tabs.setTabEnabled(2, False)
            self.clear_relationship_explorer()
            return

        entities = sorted(
            (
                entity
                for entity in self.engine.entities
                if entity.type.strip().casefold().rstrip("s")
                in CORE_RELATIONSHIP_TYPES
            ),
            key=lambda item: (item.title.casefold(), str(item.path).casefold()),
        )
        selected_path = (
            preferred_path
            or self.relationship_explorer_selector.currentData()
        )
        self.relationship_explorer_selector.blockSignals(True)
        self.relationship_explorer_selector.clear()
        for entity in entities:
            self.relationship_explorer_selector.addItem(
                f"{entity.title} ({entity.type})",
                str(entity.path),
            )
        if selected_path:
            index = self.relationship_explorer_selector.findData(str(selected_path))
            if index >= 0:
                self.relationship_explorer_selector.setCurrentIndex(index)
        elif entities:
            self.relationship_explorer_selector.setCurrentIndex(0)
        self.relationship_explorer_selector.setEnabled(bool(entities))
        self.relationship_explorer_selector.blockSignals(False)
        self.editor_tabs.setTabEnabled(2, bool(entities))
        if entities:
            self.display_selected_relationship_explorer(
                self.relationship_explorer_selector.currentIndex()
            )
        else:
            self.clear_relationship_explorer()

    def display_selected_relationship_explorer(self, index: int) -> None:
        if not self.engine or index < 0:
            self.clear_relationship_explorer()
            return
        path = self.relationship_explorer_selector.itemData(index)
        if not isinstance(path, str):
            self.clear_relationship_explorer()
            return
        entity = next(
            (item for item in self.engine.entities if str(item.path) == path),
            None,
        )
        if entity is None:
            self.clear_relationship_explorer()
            return
        self.refresh_relationship_explorer(entity)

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

    def invalidate_analysis_preview(self, _index: int = 0) -> None:
        self.analysis_revision += 1
        self.prepared_analysis_context = None
        self.analysis_approved = False
        if hasattr(self, "analysis_findings_preview"):
            self.analysis_findings_preview.clear()
            self.analysis_context_summary.setText("Choose a review, then start.")
            self._set_analysis_status("Choose a review to begin.")
            self.update_analysis_controls()

    def select_analysis_preset(
        self,
        _preset_index: int,
        kind_index: int,
        scope_index: int,
    ) -> None:
        if (
            0 <= kind_index < self.analysis_kind_input.count()
            and 0 <= scope_index < self.analysis_scope_input.count()
        ):
            self.analysis_kind_input.setCurrentIndex(kind_index)
            self.analysis_scope_input.setCurrentIndex(scope_index)

    def check_ollama_setup(self) -> None:
        self.analysis_setup_button.setEnabled(False)
        self._set_analysis_status("Checking Ollama on this computer...", "neutral")
        QApplication.processEvents()
        current_model = self.analysis_model_input.currentText().strip()
        try:
            ensure_running = getattr(OllamaProvider, "ensure_ollama_running", None)
            if callable(ensure_running):
                models = ensure_running()
            else:
                list_models = getattr(OllamaProvider, "list_installed_models", None)
                models = tuple(list_models()) if callable(list_models) else ()
        except (AIProviderError, ValueError, AttributeError) as error:
            self.logger.error("Ollama setup check failed: %s", error)
            self.analysis_installed_models = None
            self._set_analysis_status(str(error), "error")
            self.analysis_model_help.setText(
                "Open the Ollama app, then check setup again. No story text has "
                "been sent."
            )
            self.analysis_setup_button.setEnabled(True)
            self.update_analysis_controls()
            return

        self.analysis_installed_models = models
        selected_model = current_model
        if not selected_model or selected_model not in models:
            selected_model = models[0] if models else ""
        self.analysis_model_input.blockSignals(True)
        self.analysis_model_input.clear()
        self.analysis_model_input.addItems(list(models))
        self.analysis_model_input.setCurrentText(selected_model)
        self.analysis_model_input.blockSignals(False)

        if models:
            if current_model and current_model not in models:
                self._set_analysis_status(
                    f'Ollama found {len(models)} installed model(s). "{current_model}" '
                    f'is not installed, so Storyteller selected "{selected_model}".',
                    "warning",
                )
            else:
                self._set_analysis_status(
                    f"Ollama is ready. {len(models)} installed model(s) found; "
                    "no story text was sent.",
                    "success",
                )
            self.analysis_model_help.setText(
                f"Available locally: {', '.join(models)}"
            )
            self._save_model_setting(selected_model)
        else:
            self._set_analysis_status(
                "Ollama is running, but no models are installed. In a terminal, "
                "run: ollama pull llama3.2. Then check setup again.",
                "error",
            )
            self.analysis_model_help.setText(
                "No installed models were found. Install one with ollama pull."
            )
        self.analysis_setup_button.setEnabled(True)
        self.update_analysis_controls()

    def _set_analysis_status(
        self,
        message: str,
        state: str = "neutral",
    ) -> None:
        self.analysis_status.setText(message)
        self.analysis_status.setProperty("status", state)
        self.analysis_status.style().unpolish(self.analysis_status)
        self.analysis_status.style().polish(self.analysis_status)

    def analysis_options_changed(self, _value: object = None) -> None:
        if hasattr(self, "analysis_findings_preview"):
            self.analysis_revision += 1
            self.analysis_approved = False
            self.analysis_findings_preview.clear()
            self._set_analysis_status(
                "Review choice updated. Start when you are ready."
            )
            self.update_analysis_controls()

    def update_analysis_controls(self, _checked: bool = False) -> None:
        if not hasattr(self, "run_analysis_button"):
            return
        running = self.analysis_thread is not None and self.analysis_thread.is_alive()
        scope_is_project = self.analysis_scope_input.currentData() == "project"
        has_target = bool(self.current_entity) or scope_is_project
        self.run_analysis_button.setEnabled(
            bool(
                self.engine
                and not running
            )
        )
        if self.engine and not has_target:
            self.analysis_context_summary.setText(
                "Select an item in the Project tree, or choose Full Story Review."
            )
        if hasattr(self, "cancel_analysis_button"):
            self.cancel_analysis_button.setEnabled(running)

    def prepare_analysis_context(self) -> None:
        self.analysis_approved = False
        self.prepared_analysis_context = None
        self.analysis_findings_preview.clear()
        if not self.engine:
            self._set_analysis_status(
                "Open a project first, then choose a review.",
                "warning",
            )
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
                    f"{self.current_entity.title} and linked items"
                )
            else:
                context = build_project_context(
                    self.engine.entities,
                    self.engine.project.root,
                    include_types={"scene"},
                )
                scope_description = (
                    f"the full project ({len(self.engine.entities)} item(s))"
                )
            try:
                kind = AnalysisKind(self.analysis_kind_input.currentData())
            except ValueError:
                raise ValueError("Select a valid analysis type.")
            AnalysisRequest(kind=kind, context=context)
        except ValueError as error:
            self._set_analysis_status(str(error), "warning")
            self.update_analysis_controls()
            return

        self.prepared_analysis_context = context
        self.analysis_context_summary.setText(
            f"Ready to review {scope_description}. Nothing has been sent yet."
        )
        self._set_analysis_status(
            "The review is ready. Confirm before anything is sent.",
            "neutral",
        )
        self.update_analysis_controls()

    def start_ai_review(self) -> None:
        if (
            self.analysis_installed_models is None
            or (
                self.analysis_installed_models
                and self.analysis_model_input.currentText().strip()
                not in self.analysis_installed_models
            )
        ):
            self.check_ollama_setup()
            if (
                self.analysis_installed_models is None
                or not self.analysis_installed_models
            ):
                return
        if (
            self.analysis_scope_input.currentData() == "selected"
            and self.current_entity is None
        ):
            self._set_analysis_status(
                "Select a scene or another item in the Project tree, or choose "
                "Full Story Review.",
                "warning",
            )
            return
        if not self.analysis_model_input.currentText().strip():
            self._set_analysis_status(
                "Check Ollama Setup and choose an available local reviewer.",
                "warning",
            )
            return
        self.prepare_analysis_context()
        if not self.prepared_analysis_context:
            return
        if not self.confirm_ai_review():
            self._set_analysis_status(
                "Review canceled. Nothing was sent.",
                "neutral",
            )
            return
        self.analysis_approved = True
        self.run_ai_analysis()

    def confirm_ai_review(self) -> bool:
        if not self.prepared_analysis_context:
            return False
        dialog = QDialog(self)
        dialog.setWindowTitle("Start local story review?")
        dialog.resize(620, 380)
        layout = QVBoxLayout(dialog)
        heading = QLabel("Ready to start?")
        heading.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(heading)
        explanation = QLabel(
            "Storyteller will send the selected story context only to the local "
            "Ollama reviewer on this computer. It will not change your story."
        )
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
        scope_label = QLabel(self.analysis_context_summary.text())
        scope_label.setWordWrap(True)
        layout.addWidget(scope_label)
        model_label = QLabel(
            f"Local reviewer: {self.analysis_model_input.currentText()}"
        )
        model_label.setWordWrap(True)
        layout.addWidget(model_label)
        layout.addWidget(QLabel("Optional question or concern"))
        question_input = QPlainTextEdit()
        question_input.setPlaceholderText(
            "For example: Are there any continuity problems in this scene?"
        )
        question_input.setMaximumHeight(120)
        layout.addWidget(question_input)
        buttons = QHBoxLayout()
        back_button = QPushButton("Go back")
        start_button = QPushButton("Start Local Review")
        start_button.setProperty("accent", True)
        back_button.clicked.connect(dialog.reject)
        start_button.clicked.connect(dialog.accept)
        buttons.addStretch()
        buttons.addWidget(back_button)
        buttons.addWidget(start_button)
        layout.addLayout(buttons)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        self.analysis_user_question = (
            question_input.toPlainText().strip()
            if accepted
            else ""
        )
        return accepted

    def run_ai_analysis(self) -> None:
        if not self.engine or not self.prepared_analysis_context:
            self._set_analysis_status(
                "Preview the text first, then review and approve it.",
                "warning",
            )
            return
        if not self.analysis_approved:
            self._set_analysis_status(
                "Review the text in the confirmation window before starting.",
                "warning",
            )
            return
        if self.analysis_thread is not None and self.analysis_thread.is_alive():
            return
        try:
            kind = AnalysisKind(self.analysis_kind_input.currentData())
        except ValueError:
            self._set_analysis_status(
                "Choose what kind of review you want.",
                "warning",
            )
            return
        try:
            request = AnalysisRequest(
                kind,
                self.prepared_analysis_context,
                self.analysis_user_question,
            )
            provider = OllamaProvider(self.analysis_model_input.currentText())
        except ValueError as error:
            self._set_analysis_status(str(error), "warning")
            return

        self.analysis_approved = False
        self.analysis_findings_preview.clear()
        self._set_analysis_status(
            f"Running your local review with {provider.display_name}. "
            "Large or slow models can take several minutes.",
            "neutral",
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
        self._set_analysis_status(
            "Cancellation requested. Any result already running locally "
            "will be discarded.",
            "warning",
        )
        self.cancel_analysis_button.setEnabled(False)

    def analysis_completed(self, result: object) -> None:
        if self.active_analysis_revision != self.analysis_revision:
            self._set_analysis_status(
                "The review finished for earlier settings; its result was discarded.",
                "warning",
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
        self._set_analysis_status(
            "Review complete. Read the findings critically; nothing was saved "
            "to your story files.",
            "success",
        )
        self._release_analysis_worker()

    def analysis_failed(self, error: str) -> None:
        self.logger.error("Story Coach review failed: %s", error)
        if self.active_analysis_revision != self.analysis_revision:
            self._set_analysis_status(
                "The review ended for earlier settings; its result was discarded.",
                "warning",
            )
            self._release_analysis_worker()
            return
        self.analysis_findings_preview.clear()
        self._set_analysis_status(f"Local review needs attention: {error}", "error")
        self._release_analysis_worker()

    def _release_analysis_worker(self) -> None:
        self.analysis_worker = None
        self.analysis_thread = None
        self.active_analysis_revision = None
        self.update_analysis_controls()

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
    def _file_signature(path: Path) -> tuple[int, int] | None:
        try:
            file_stat = path.stat()
            return file_stat.st_mtime_ns, file_stat.st_size
        except OSError:
            return None

    def _connect_autosave_signals(self) -> None:
        for widget in (
            self.title_input,
            self.status_input,
            self.type_input,
            self.pov_input,
            self.story_day_input,
            self.scene_order_input,
            self.time_of_day_input,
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
        # Spelling runs on explicit user action so it cannot interrupt typing.
        self.characters_input.model().itemChanged.connect(self._mark_editor_dirty)
        self.locations_input.model().itemChanged.connect(self._mark_editor_dirty)
        self.plotlines_input.model().itemChanged.connect(self._mark_editor_dirty)
        self.analysis_model_input.currentTextChanged.connect(
            self._save_model_setting
        )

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
        self._apply_theme_selector_font()
        if self.engine:
            self.refresh_timeline()
        self.app_settings = load_settings()
        self.app_settings["theme"] = theme_name
        if save_settings(self.app_settings):
            self.logger.info("Theme changed to %s", theme_name)
        else:
            self.logger.error("Could not persist theme setting")

    def schedule_live_spelling(self) -> None:
        if getattr(self, "loading_editor", False):
            return
        self.live_spelling_timer.start()

    def clear_live_spelling(self) -> None:
        if hasattr(self, "live_spelling_timer"):
            self.live_spelling_timer.stop()
        if hasattr(self, "live_spelling_revision"):
            self.live_spelling_revision += 1
        self.live_spelling_issues = {}
        self.body_editor.setExtraSelections([])

    def refresh_live_spelling(self) -> None:
        if (
            not self.current_entity
            or not self.engine
            or getattr(self, "loading_editor", False)
        ):
            self.clear_live_spelling()
            return

        text = self.body_editor.toPlainText()
        if len(text) > 100_000:
            self.body_editor.setExtraSelections([])
            return

        self.live_spelling_revision += 1
        revision = self.live_spelling_revision
        if self.live_spelling_thread and self.live_spelling_thread.is_alive():
            self.live_spelling_timer.start()
            return

        self.live_spelling_worker = LiveSpellingWorker(
            revision,
            text,
            self.engine.project.root,
        )
        self.live_spelling_worker.completed.connect(
            self._live_spelling_completed
        )
        self.live_spelling_thread = Thread(
            target=self.live_spelling_worker.run,
            name="storyteller-live-spelling",
            daemon=True,
        )
        self.live_spelling_thread.start()

    def _live_spelling_completed(
        self,
        revision: int,
        payload: object,
    ) -> None:
        if revision != self.live_spelling_revision:
            return
        if (
            isinstance(payload, tuple)
            and len(payload) == 2
            and isinstance(payload[0], tuple)
        ):
            misspelled_words, issues_payload = payload
            self.live_spelling_issues = {
                str(word).casefold(): tuple(suggestions)
                for word, suggestions in issues_payload
            }
        else:
            misspelled_words = payload
            self.live_spelling_issues = {}
        misspelled = set(misspelled_words)
        if not misspelled:
            self.body_editor.setExtraSelections([])
            return

        text = self.body_editor.toPlainText()
        extra_selections = []
        word_pattern = re.compile(r"[A-Za-z]+(?:['\u2019-][A-Za-z]+)*")
        for match in word_pattern.finditer(text):
            if match.group(0).strip("\u2019").casefold() not in misspelled:
                continue
            cursor = QTextCursor(self.body_editor.document())
            cursor.setPosition(match.start())
            cursor.setPosition(match.end(), QTextCursor.MoveMode.KeepAnchor)
            selection = QTextEdit.ExtraSelection()
            selection.cursor = cursor
            selection.format.setUnderlineStyle(
                QTextCharFormat.UnderlineStyle.SpellCheckUnderline
            )
            selection.format.setUnderlineColor(QColor("#e56b6f"))
            extra_selections.append(selection)
            if len(extra_selections) >= 500:
                break
        self.body_editor.setExtraSelections(extra_selections)

    def show_editor_spelling_context_menu(self, position) -> None:
        menu = self.body_editor.createStandardContextMenu(position)
        cursor = self.body_editor.cursorForPosition(position)
        word_cursor = QTextCursor(cursor)
        word_cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        word = word_cursor.selectedText().strip("\u2019").casefold()
        if not word:
            menu.popup(self.body_editor.mapToGlobal(position))
            return

        suggestions = self.live_spelling_issues.get(word)
        if not suggestions:
            menu.popup(self.body_editor.mapToGlobal(position))
            return

        menu.addSeparator()
        suggestions_menu = menu.addMenu("Spelling Suggestions")
        for suggestion in suggestions:
            suggestions_menu.addAction(
                suggestion,
                lambda checked=False,
                replacement=suggestion,
                target_cursor=QTextCursor(word_cursor): self._replace_misspelled_word(
                    target_cursor,
                    replacement,
                ),
            )
        if self.engine:
            menu.addAction(
                f"Add {word_cursor.selectedText()} to Project Dictionary",
                lambda: self._add_word_to_spelling_dictionary(
                    word,
                    "Project",
                ),
            )
        menu.addAction(
            f"Add {word_cursor.selectedText()} to Personal Dictionary",
            lambda: self._add_word_to_spelling_dictionary(
                word,
                "Personal",
            ),
        )
        menu.popup(self.body_editor.mapToGlobal(position))

    def _replace_misspelled_word(
        self,
        cursor: QTextCursor,
        replacement: str,
    ) -> None:
        cursor.insertText(replacement)
        self.editor_dirty = True
        self.save_status_label.setText("Unsaved...")
        self.autosave_timer.start()
        self.refresh_live_spelling()

    def _add_word_to_spelling_dictionary(
        self,
        word: str,
        scope: str,
    ) -> None:
        if scope == "Project" and self.engine:
            add_project_word(self.engine.project.root, word)
        else:
            add_personal_word(word)
        self.refresh_live_spelling()
        self.save_status_label.setText(f"Added {word} to {scope.lower()} dictionary")

    def check_current_spelling(self) -> None:
        if not self.current_entity:
            QMessageBox.information(
                self,
                "Item required",
                "Select a Markdown item to check.",
            )
            return
        issues = check_spelling(
            self.body_editor.toPlainText(),
            self.engine.project.root if self.engine else None,
        )
        if not issues:
            QMessageBox.information(
                self,
                "Spelling check",
                "No misspellings were found.",
            )
            return
        lines = []
        for issue in issues:
            suggestions = ", ".join(issue.suggestions) or "No suggestion"
            lines.append(
                f"{issue.word} ({issue.count}x) - {suggestions}"
            )
        choice = QMessageBox.question(
            self,
            "Spelling issues",
            "\n".join(lines)
            + "\n\nAdd the first misspelled word to a dictionary?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        word, accepted = QInputDialog.getText(
            self,
            "Add spelling word",
            "Correctly spelled word:",
            text=issues[0].word,
        )
        if not accepted:
            return
        scope, accepted = QInputDialog.getItem(
            self,
            "Dictionary scope",
            "Dictionary:",
            ["Project", "Personal"],
            0,
            False,
        )
        if not accepted:
            return
        if scope == "Project" and self.engine:
            add_project_word(self.engine.project.root, word)
        else:
            add_personal_word(word)
        self.refresh_live_spelling()

    def set_editor_font_family(self, family: str) -> None:
        self.app_settings = load_settings()
        self.app_settings["editor_font_family"] = family
        save_settings(self.app_settings)
        self._apply_editor_font_setting()

    def set_editor_font_size(self, size: int) -> None:
        self.app_settings = load_settings()
        self.app_settings["editor_font_size"] = int(size)
        save_settings(self.app_settings)
        self._apply_editor_font_setting()

    def _apply_editor_font_setting(self) -> None:
        family = str(
            self.app_settings.get("editor_font_family", "Georgia")
        ).strip() or "Georgia"
        size = int(self.app_settings.get("editor_font_size", 15) or 15)
        font = QFont(family, max(8, min(32, size)))
        self.body_editor.setFont(font)

    def toggle_focus_mode(self) -> None:
        if self.focus_overlay.isVisible():
            self.exit_focus_mode()
        else:
            self.focus_mode_button.setText("Opening Focus Mode...")
            QApplication.processEvents()
            self.enter_focus_mode()

    def enter_focus_mode(self) -> None:
        if self.focus_overlay.isVisible():
            return
        if not self.body_editor.toPlainText().strip():
            QMessageBox.information(
                self,
                "Writing required",
                "Open an item or folder before entering Focus Mode.",
            )
            return

        self.editor_tabs.setCurrentIndex(0)
        self._focus_editor_layout_index = self.editor_panel_layout.indexOf(
            self.body_editor
        )
        central_widget = self.centralWidget()
        if central_widget is not None:
            from PySide6.QtWidgets import QGraphicsBlurEffect

            central_blur = QGraphicsBlurEffect(self)
            # A large blur radius is expensive for the full, widget-heavy
            # application window. A smaller radius keeps the background soft
            # while making Focus Mode open more quickly.
            central_blur.setBlurRadius(8)
            central_widget.setGraphicsEffect(central_blur)
            menu_blur = QGraphicsBlurEffect(self)
            menu_blur.setBlurRadius(8)
            self.menuBar().setGraphicsEffect(menu_blur)
        self.focus_overlay.update_geometry(self.rect())
        self.focus_overlay.show_editor(self.body_editor, self.app_settings)
        self._focus_read_aloud_layout_index = self.editor_panel_layout.indexOf(
            self.read_aloud_widget
        )
        self.editor_panel_layout.removeWidget(self.read_aloud_widget)
        self.focus_overlay.attach_read_aloud(self.read_aloud_widget)
        if hasattr(self, "focus_mode_button"):
            self.focus_mode_button.setText("Exit Focus Mode")

    def exit_focus_mode(self) -> None:
        self.stop_read_aloud()
        if not self.focus_overlay.isVisible():
            return
        editor = self.focus_overlay.release_editor()
        self.focus_overlay.detach_read_aloud(self.read_aloud_widget)
        self.editor_panel_layout.insertWidget(
            max(
                0,
                getattr(self, "_focus_read_aloud_layout_index", 3),
            ),
            self.read_aloud_widget,
        )
        if editor is not None:
            self.editor_panel_layout.insertWidget(
                max(0, getattr(self, "_focus_editor_layout_index", 3)),
                editor,
            )
        central_widget = self.centralWidget()
        if central_widget is not None:
            central_widget.setGraphicsEffect(None)
        self.menuBar().setGraphicsEffect(None)
        self._apply_editor_font_setting()
        editor = editor or self.body_editor
        editor.setFocus()
        if hasattr(self, "focus_mode_button"):
            self.focus_mode_button.setText("Enter Focus Mode")

    def _save_focus_mode_settings(self, settings: dict) -> None:
        self.app_settings = load_settings()
        self.app_settings.update(settings)
        if not save_settings(self.app_settings):
            self.logger.error("Could not persist Focus Mode settings")

    def set_project_target(self, value: int) -> None:
        if not self.engine:
            return
        try:
            self.engine.set_target_word_count(value if value > 0 else None)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Unable to save project target", str(error))
            return
        self.refresh_statistics()

    def refresh_statistics(self) -> None:
        if not self.engine:
            self.scene_statistics_label.setText(
                "Select a scene to view live writing statistics."
            )
            self.manuscript_statistics_label.setText(
                "Open a project to view manuscript statistics."
            )
            self.project_target_input.blockSignals(True)
            self.project_target_input.setValue(0)
            self.project_target_input.blockSignals(False)
            return

        self.project_target_input.blockSignals(True)
        self.project_target_input.setValue(
            self.engine.project.target_word_count or 0
        )
        self.project_target_input.blockSignals(False)

        if self.current_entity and self.current_entity.type.strip().casefold() in {
            "scene",
            "scenes",
        }:
            scene_text = self.body_editor.toPlainText()
            from storyteller.engine.statistics import calculate_text_statistics

            statistics = calculate_text_statistics(scene_text)
            common_words = ", ".join(
                f"{word} ({count})"
                for word, count in statistics.common_words
            ) or "None"
            self.scene_statistics_label.setText(
                f"Words: {statistics.word_count}\n"
                f"Characters: {statistics.character_count} "
                f"({statistics.character_count_without_whitespace} without whitespace)\n"
                f"Paragraphs: {statistics.paragraph_count}\n"
                f"Sentences: {statistics.sentence_count}\n"
                f"Average paragraph: {statistics.average_paragraph_length:.1f} words\n"
                f"Average sentence: {statistics.average_sentence_length:.1f} words\n"
                f"Reading time: {statistics.reading_time_minutes:.1f} minutes\n"
                f"Top 20 common words: {common_words}"
            )
        else:
            self.scene_statistics_label.setText(
                "Select a scene to view live writing statistics."
            )

        manuscript = self.engine.manuscript_statistics()
        common_words = ", ".join(
            f"{word} ({count})"
            for word, count in manuscript.text.common_words
        ) or "None"
        target_text = ""
        if manuscript.target_word_count:
            target_text = (
                f"\nProject target: {manuscript.target_word_count:,} words\n"
                f"Completion: {manuscript.completion_percentage:.1f}% "
                f"({manuscript.remaining_word_count:,} words remaining)"
            )
        self.manuscript_statistics_label.setText(
            f"Scenes: {manuscript.scene_count}\n"
            f"Words: {manuscript.word_count}\n"
            f"Characters: {manuscript.text.character_count} "
            f"({manuscript.text.character_count_without_whitespace} without whitespace)\n"
            f"Paragraphs: {manuscript.text.paragraph_count}\n"
            f"Sentences: {manuscript.text.sentence_count}\n"
            f"Average paragraph: {manuscript.text.average_paragraph_length:.1f} words\n"
            f"Average sentence: {manuscript.text.average_sentence_length:.1f} words\n"
            f"Reading time: {manuscript.text.reading_time_minutes:.1f} minutes\n"
            f"Top 20 common words: {common_words}"
            f"{target_text}"
        )

    def _optional_tab_changed(self, _index: int) -> None:
        if self.optional_tabs.currentWidget() is self.statistics_tab:
            self.refresh_statistics()

    def _apply_theme_selector_font(self) -> None:
        theme_font = self.theme_input.font()
        theme_font.setPointSize(14)
        self.theme_input.setFont(theme_font)
        self.theme_input.view().setFont(theme_font)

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
        self.save_current(refresh_project=False)

    def clear_current_editor(self) -> None:
        self.loading_editor = True
        self.title_input.clear()
        self.type_input.setCurrentIndex(0)
        self.status_input.setCurrentIndex(0)
        self.description_input.clear()
        self.pov_input.setCurrentIndex(-1)
        self.story_day_input.clear()
        self.scene_order_input.clear()
        self.time_of_day_input.clear()
        self.characters_input.clear_checked()
        self.locations_input.clear_checked()
        self.plotlines_input.clear_checked()
        self.body_editor.clear()
        self.body_editor.setHidden(False)
        self.media_preview_scroll.setHidden(True)
        self.clear_live_spelling()
        self.current_entity = None
        self.loaded_entity_signature = None
        self.editor_dirty = False
        self.loading_editor = False

    def _setup_media_browser(self) -> None:
        """Initialize and set up the media browser tab."""
        if not self.engine or self.media_manager is None:
            return
        
        # Clear old tab content
        old_layout = self.media_browser_tab.layout()
        if old_layout is not None:
            while old_layout.count():
                item = old_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        
        # Create new media browser
        self.media_browser = MediaBrowser(self.engine)
        new_layout = QVBoxLayout()
        new_layout.setContentsMargins(0, 0, 0, 0)
        new_layout.addWidget(self.media_browser)
        self.media_browser.media_preview_requested.connect(self.select_media)
        self.media_browser_tab.setLayout(new_layout)

    def _handle_multi_select(self, paths: list[Path]) -> None:
        """Handle multi-selection of entities from the project navigator.
        
        Args:
            paths: List of selected entity paths.
        """
        self.selected_entities = paths
        if paths:
            self.logger.info("Selected %d entities", len(paths))
        if len(paths) == 1:
            return
        if len(paths) == 0:
            return
            self.save_status_label.clear()
            self.loading_editor = False
            self.refresh_statistics()
            return

        self.current_entity = None
        self.loaded_entity_signature = None
        self.editor_dirty = False
        self.title_input.clear()
        self.body_editor.clear()
        self.body_editor.setHidden(False)
        self.media_preview_scroll.setHidden(True)
        self.save_status_label.clear()
        self.loading_editor = False
        self.refresh_statistics()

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

    def save_current(self, refresh_project: bool = True) -> None:
        if not self.engine or not self.current_entity:
            return
        editor_cursor = self.body_editor.textCursor()
        cursor_position = editor_cursor.position()
        cursor_anchor = editor_cursor.anchor()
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
                scene_order_text = self.scene_order_input.text().strip()
                if scene_order_text:
                    try:
                        entity.metadata["scene_order"] = int(scene_order_text)
                    except ValueError:
                        entity.metadata["scene_order"] = scene_order_text
                else:
                    entity.metadata.pop("scene_order", None)
                time_of_day_text = self.time_of_day_input.text().strip()
                if time_of_day_text:
                    entity.metadata["time_of_day"] = time_of_day_text
                else:
                    entity.metadata.pop("time_of_day", None)
                entity.metadata["characters"] = self.characters_input.selected_values()
                entity.metadata["locations"] = self.locations_input.selected_values()
                entity.metadata["plotlines"] = self.plotlines_input.selected_values()
            elif original_type.strip().casefold() in {"scene", "scenes"}:
                for field in (
                    "pov",
                    "story_day",
                    "scene_order",
                    "time_of_day",
                    "characters",
                    "locations",
                    "plotlines",
                ):
                    entity.metadata.pop(field, None)
            if entity.type != original_type:
                self.engine.reclassify_entity(entity, entity.type)
            else:
                if self.watcher is not None:
                    self.watcher.ignore_path(entity.path)
                self.engine.save_entity(entity, reindex=refresh_project)
            self.loaded_entity_signature = self._file_signature(entity.path)
            self.editor_dirty = False
            self.logger.info("Saved entity %s", entity.path)
            if refresh_project:
                self.refresh_project()
                self.project_navigator.select_path(entity.path)
            self.editor_dirty = False
            self.autosave_timer.stop()
            if self.current_entity is not None:
                self.loaded_entity_signature = self._file_signature(
                    self.current_entity.path
                )
            # refresh_project() and navigator selection may reload this same
            # document with setPlainText(), which resets the cursor to zero.
            # Restore the saved insertion point and selection after that reload.
            restored_cursor = self.body_editor.textCursor()
            document_end = max(0, self.body_editor.document().characterCount() - 1)
            restored_cursor.setPosition(min(cursor_anchor, document_end))
            restored_cursor.setPosition(
                min(cursor_position, document_end),
                QTextCursor.MoveMode.KeepAnchor,
            )
            self.body_editor.setTextCursor(restored_cursor)
            self.save_status_label.setText("Saved")
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to save current entity")
            self.save_status_label.setText("Save failed")
            QMessageBox.warning(self, "Unable to save item", str(error))

    def create_entity_dialog(self) -> None:
        """Create a new entity, inferring type from current folder context."""
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return
        
        entity_type = self._infer_entity_type_from_context()
        
        try:
            existing = [
                entity for entity in self.engine.entities
                if entity.type.strip().casefold() == entity_type.casefold()
            ]
            entity_num = len(existing) + 1
            title = f"{entity_type.title()} {entity_num}"
            
            entity = self.engine.create_entity(entity_type, title)
            self.refresh_project()
            self.project_navigator.select_path(entity.path)
            self.search_input.clear()
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to create entity")
            QMessageBox.warning(self, "Unable to create entity", str(error))

    def _infer_entity_type_from_context(self) -> str:
        """Determine entity type from current navigator selection or default to 'note'."""
        if not self.engine or not self.engine.project:
            return "note"
        
        # Try to get the current item from the navigator
        current_item = self.project_navigator.currentItem()
        if current_item:
            # Get the data path from the item
            item_path = current_item.data(0, Qt.ItemDataRole.UserRole)
            if item_path:
                try:
                    item_path = Path(item_path)
                    # Get the relative path from project root
                    rel_path = item_path.relative_to(self.engine.project.root)
                    # Get the first folder in the path
                    first_folder = rel_path.parts[0] if rel_path.parts else None
                    
                    if first_folder:
                        # Map folder name to entity type
                        for dir_name, entity_type in self.engine.project.directories.items():
                            if dir_name.casefold() == first_folder.casefold():
                                return entity_type
                except (ValueError, IndexError):
                    pass
        
        return "note"

    def create_scene_quick(self) -> None:
        """Quickly create a new entity with Ctrl+N (auto-generates name based on type)."""
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return
        
        self.create_entity_dialog()



    def create_folder(self) -> None:
        if not self.engine:
            QMessageBox.information(self, "Project required", "Create or open a project first.")
            return
        name, accepted = QInputDialog.getText(self, "Create Folder", "Folder name:")
        if not accepted:
            return
        try:
            folder = self.engine.create_folder(self.engine.project.root, name)
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to create folder")
            QMessageBox.warning(self, "Unable to create folder", str(error))
            return
        self.search_input.clear()
        self.refresh_project()
        self.project_navigator.select_path(folder)

    def copy_project_item(self, source_path: str) -> None:
        if not self.engine:
            return
        try:
            copied = self.engine.copy_project_item(Path(source_path))
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to copy project item")
            QMessageBox.warning(self, "Unable to copy", str(error))
            return
        self.search_input.clear()
        self.refresh_project()
        self.project_navigator.select_path(copied)

    def delete_project_item(self, source_path: str) -> None:
        if not self.engine:
            return
        source = Path(source_path)
        kind = "folder" if source.is_dir() else "file"
        choice = QMessageBox.question(
            self,
            f"Delete {kind}",
            f"Delete {source.name}? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        try:
            self.engine.delete_project_item(source)
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to delete project item")
            QMessageBox.warning(self, "Unable to delete", str(error))
            return
        self.search_input.clear()
        self.refresh_project()
        self.select_entity(None)

    def rename_project_item(self, source_path: str) -> None:
        if not self.engine:
            return
        source = Path(source_path)
        name, accepted = QInputDialog.getText(
            self,
            "Rename",
            "New name:",
            text=source.stem if source.is_file() else source.name,
        )
        if not accepted:
            return
        try:
            if source.is_dir():
                renamed = self.engine.rename_folder(source, name)
            else:
                entity = next(
                    (item for item in self.engine.entities if item.path == source),
                    None,
                )
                if entity is not None:
                    renamed = self.engine.rename_entity(entity, name)
                else:
                    renamed = self.engine.rename_file(source, name)
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to rename project item")
            QMessageBox.warning(self, "Unable to rename", str(error))
            return
        self.refresh_project()
        self.project_navigator.select_path(renamed)

    def reclassify_entities(
        self,
        source_paths: list[str],
        entity_type: str,
    ) -> None:
        if not self.engine:
            return
        reclassified = 0
        try:
            for source_path in source_paths:
                source = Path(source_path)
                entity = next(
                    (item for item in self.engine.entities if item.path == source),
                    None,
                )
                if entity is None:
                    continue
                self.engine.reclassify_entity(entity, entity_type)
                reclassified += 1
        except (OSError, ValueError) as error:
            self.logger.exception("Unable to reclassify selected items")
            QMessageBox.warning(
                self,
                "Unable to reclassify",
                str(error),
            )
            return

        self.selected_entities = []
        self.refresh_project()
        self.save_status_label.setText(
            f"Reclassified {reclassified} item{'s' if reclassified != 1 else ''}"
        )

    def move_entity(self, source_path: str, destination_path: str) -> None:
        if not self.engine:
            return
        try:
            source = Path(source_path)
            destination = Path(destination_path)
            if source.is_dir():
                moved_path = self.engine.move_folder(source, destination)
            else:
                entity = next(
                    (item for item in self.engine.entities if item.path == source),
                    None,
                )
                if entity is not None:
                    moved_path = self.engine.move_entity(entity, destination).path
                else:
                    moved_path = self.engine.move_file(source, destination)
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

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "current_media_pixmap") and self.current_media_pixmap is not None:
            QTimer.singleShot(0, self._refresh_media_preview_pixmap)
        if hasattr(self, "focus_overlay") and self.focus_overlay.isVisible():
            self.focus_overlay.update_geometry(self.rect())

    def closeEvent(self, event) -> None:
        self.stop_read_aloud()
        self.exit_focus_mode()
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
        if not self._confirm_pending_voice_capture():
            if self.editor_dirty:
                self.autosave_timer.start()
            if self.review_notes_dirty:
                self.review_autosave_timer.start()
            event.ignore()
            return
        if self.watcher:
            self.watcher.stop()
            self.watcher = None
        if self.engine:
            try:
                self.engine.save_all_entities()
            except (OSError, ValueError) as error:
                self.logger.exception("Unable to save project before application exit")
                QMessageBox.warning(
                    self,
                    "Unable to save project",
                    f"The project could not be fully saved, so the application remains open.\n\n{error}",
                )
                event.ignore()
                return
            self.engine.close()
        super().closeEvent(event)
