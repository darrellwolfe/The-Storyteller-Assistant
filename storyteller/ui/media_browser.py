"""Media browser and viewer UI widget for story projects.

Provides a visual interface for managing, importing, and viewing media files
within story projects. Supports drag-and-drop import and media preview.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal, QSize, QRect, QMimeData
from PySide6.QtGui import QPixmap, QIcon, QDrag
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QGridLayout,
    QFrame,
    QMessageBox,
    QFileDialog,
    QMenu,
    QLayout,
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

from storyteller.engine.media_manager import MediaManager, MEDIA_TYPES

if TYPE_CHECKING:
    from storyteller.engine.story_engine import StoryEngine

LOGGER = logging.getLogger("storyteller.ui.media_browser")

# Thumbnail size for media preview
THUMBNAIL_SIZE = QSize(120, 120)
PREVIEW_SIZE = QSize(300, 300)


class FlowLayout(QLayout):
    def __init__(self, parent=None, margin=0, h_spacing=-1, v_spacing=-1):
        super().__init__(parent)
        self._items = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientations(Qt.Orientation(0))

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._layout(QRect(0, 0, width, 0), False)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._layout(rect, True)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        return QSize(
            size.width() + margins.left() + margins.right(),
            size.height() + margins.top() + margins.bottom(),
        )

    def _layout(self, rect: QRect, move: bool) -> int:
        margins = self.contentsMargins()
        effective = rect.adjusted(
            margins.left(),
            margins.top(),
            -margins.right(),
            -margins.bottom(),
        )
        x = effective.x()
        y = effective.y()
        line_height = 0

        for item in self._items:
            size = item.sizeHint()
            next_x = x + size.width()
            if next_x - effective.x() > effective.width() and line_height > 0:
                x = effective.x()
                y += line_height + self._v_spacing
                line_height = 0
            if move:
                item.setGeometry(QRect(x, y, size.width(), size.height()))
            x += size.width() + self._h_spacing
            line_height = max(line_height, size.height())

        return y + line_height - rect.y() + margins.bottom()


class MediaThumbnail(QFrame):
    """Widget representing a single media file thumbnail with preview and actions."""

    media_deleted = Signal(str)  # Emits relative path
    media_opened = Signal(str)  # Emits relative path

    def __init__(self, media_file, parent=None):
        """Initialize media thumbnail.

        Args:
            media_file: MediaFile object to display.
            parent: Parent widget.
        """
        super().__init__(parent)
        self.media_file = media_file
        self.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        self.setStyleSheet("QFrame { border: 1px solid #444; border-radius: 4px; padding: 4px; }")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedWidth(THUMBNAIL_SIZE.width() + 16)
        self.setMinimumHeight(172)

        layout = QVBoxLayout()
        self.setLayout(layout)
        layout.setContentsMargins(0, 0, 0, 0)

        # Thumbnail preview
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setFixedSize(THUMBNAIL_SIZE)
        self._load_thumbnail()
        layout.addWidget(self.preview_label)

        # Filename label
        self.filename_label = QLabel(media_file.filename)
        self.filename_label.setWordWrap(True)
        self.filename_label.setMaximumWidth(THUMBNAIL_SIZE.width())
        self.filename_label.setStyleSheet("font-size: 10px; color: #ccc;")
        layout.addWidget(self.filename_label)

        # Category badge
        category_label = QLabel(f"[{media_file.category.upper()}]")
        category_label.setStyleSheet("font-size: 8px; color: #888;")
        layout.addWidget(category_label)

        # Context menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

    def _load_thumbnail(self) -> None:
        """Load and display thumbnail for the media file."""
        try:
            if self.media_file.category == "image":
                pixmap = QPixmap(str(self.media_file.path))
                if pixmap.isNull():
                    self._set_placeholder_icon("image")
                else:
                    scaled = pixmap.scaledToHeight(THUMBNAIL_SIZE.height(), Qt.TransformationMode.SmoothTransformation)
                    self.preview_label.setPixmap(scaled)
            else:
                # Use category-based icons for non-image files
                self._set_placeholder_icon(self.media_file.category)
        except Exception as error:
            LOGGER.warning("Failed to load thumbnail for %s: %s", self.media_file.filename, error)
            self._set_placeholder_icon("document")

    def _set_placeholder_icon(self, category: str) -> None:
        """Set a placeholder icon based on media category."""
        icon_text = {
            "image": "🖼️",
            "audio": "🔊",
            "video": "🎬",
            "document": "📄",
        }.get(category, "📁")

        self.preview_label.setText(icon_text)
        self.preview_label.setStyleSheet(
            "QLabel { font-size: 48px; color: #666; "
            "background-color: #222; border-radius: 4px; }"
        )

    def _show_context_menu(self, pos) -> None:
        """Show context menu for media operations."""
        menu = QMenu(self)
        
        open_action = menu.addAction("Open")
        open_action.triggered.connect(lambda: self.media_opened.emit(self.media_file.relative_path))
        
        menu.addSeparator()
        
        delete_action = menu.addAction("Delete from Project")
        delete_action.triggered.connect(self._delete_media)
        
        menu.exec(self.mapToGlobal(pos))

    def _delete_media(self) -> None:
        """Delete the media file from the project."""
        reply = QMessageBox.question(
            self,
            "Delete Media",
            f"Delete '{self.media_file.filename}' from the project?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.media_deleted.emit(self.media_file.relative_path)

    def mousePressEvent(self, event) -> None:
        """Handle mouse press for opening media."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.media_opened.emit(self.media_file.relative_path)
        super().mousePressEvent(event)


class MediaBrowser(QWidget):
    """Media browser widget for viewing and managing project media files."""

    media_imported = Signal(str)  # Emits relative path
    media_deleted = Signal(str)   # Emits relative path
    media_linked = Signal(str)    # Emits relative path (for linking to scenes)
    media_preview_requested = Signal(str)

    def __init__(self, engine: StoryEngine, parent=None):
        """Initialize media browser.

        Args:
            engine: The story engine providing project context.
            parent: Parent widget.
        """
        super().__init__(parent)
        self.engine = engine
        self.media_manager = MediaManager(engine)
        self.current_category_filter = None  # None means show all

        self._setup_ui()
        self._refresh_media_list()

    def _setup_ui(self) -> None:
        """Set up the user interface."""
        self.setAcceptDrops(True)
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Header with controls
        header = QHBoxLayout()
        
        title = QLabel("Project Media")
        title.setStyleSheet("font-weight: bold; font-size: 12px;")
        header.addWidget(title)
        
        header.addStretch()

        # Category filter buttons
        for category in ["All", "Images", "Audio", "Video", "Documents"]:
            btn = QPushButton(category)
            btn.setMaximumWidth(80)
            btn.setCheckable(True)
            if category == "All":
                btn.setChecked(True)
            btn.clicked.connect(lambda checked, cat=category: self._filter_by_category(cat))
            header.addWidget(btn)

        # Import button
        import_btn = QPushButton("Import Media")
        import_btn.setObjectName("accentImport")
        import_btn.setProperty("accent", "true")
        import_btn.setMinimumHeight(44)
        import_btn.setMinimumWidth(150)
        import_btn.setStyleSheet(
            "QPushButton#accentImport { font-size: 14px; font-weight: 700; "
            "padding: 10px 18px; }"
        )
        import_btn.clicked.connect(self._import_media)
        header.addWidget(import_btn)

        layout.addLayout(header)

        # Scroll area for media thumbnails
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background-color: #1a1a1a; }")

        self.media_grid_widget = QWidget()
        self.media_grid = FlowLayout(
            self.media_grid_widget,
            margin=8,
            h_spacing=12,
            v_spacing=12,
        )

        scroll.setWidget(self.media_grid_widget)
        layout.addWidget(scroll)

        # Status bar
        self.status_label = QLabel("No media files")
        self.status_label.setStyleSheet("font-size: 10px; color: #888;")
        layout.addWidget(self.status_label)

    def _filter_by_category(self, category: str) -> None:
        """Filter media display by category.

        Args:
            category: Category name ("All", "Images", "Audio", "Video", "Documents").
        """
        if category == "All":
            self.current_category_filter = None
        else:
            # Map display name to category key
            category_map = {
                "Images": "image",
                "Audio": "audio",
                "Video": "video",
                "Documents": "document",
            }
            self.current_category_filter = category_map.get(category)

        # Update button states
        for btn in self.findChildren(QPushButton):
            if btn.text() in ["All", "Images", "Audio", "Video", "Documents"]:
                btn.setChecked(btn.text() == category)

        self._refresh_media_list()

    def _import_media(self) -> None:
        """Open file dialog to import media files."""
        # Build filter string
        all_formats = []
        for category, extensions in MEDIA_TYPES.items():
            patterns = " ".join(f"*{ext}" for ext in sorted(extensions))
            all_formats.append(patterns)

        filter_str = "All Media (" + " ".join(all_formats) + ");;"
        filter_str += "Images (*.jpg *.jpeg *.png *.gif *.webp *.bmp *.svg *.tiff);;"
        filter_str += "Audio (*.mp3 *.wav *.flac *.aac *.ogg *.m4a *.wma);;"
        filter_str += "Video (*.mp4 *.webm *.mkv *.mov *.avi *.flv *.wmv *.m4v);;"
        filter_str += "Documents (*.pdf *.txt *.doc *.docx *.odt);;"
        filter_str += "All Files (*.*)"

        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Import Media",
            "",
            filter_str,
        )

        for file_path in file_paths:
            self._import_single_file(Path(file_path))

    def _import_single_file(self, file_path: Path) -> None:
        """Import a single media file.

        Args:
            file_path: Path to the file to import.
        """
        try:
            media_file = self.media_manager.import_media(file_path)
            self.media_imported.emit(media_file.relative_path)
            self._refresh_media_list()
        except (FileNotFoundError, ValueError, RuntimeError) as error:
            QMessageBox.warning(self, "Import Failed", f"Could not import file: {error}")
            LOGGER.error("Media import failed: %s", error)

    def _refresh_media_list(self) -> None:
        """Refresh the display of media files."""
        # Clear current grid
        while self.media_grid.count():
            item = self.media_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Get media files
        try:
            media_files = self.media_manager.list_project_media(self.current_category_filter)
        except Exception as error:
            LOGGER.error("Failed to list media: %s", error)
            media_files = []

        # Display media files
        for media_file in sorted(media_files, key=lambda m: m.filename):
            thumbnail = MediaThumbnail(media_file)
            thumbnail.media_opened.connect(self._open_media)
            thumbnail.media_deleted.connect(self._delete_media)
            self.media_grid.addWidget(thumbnail)

        # Add spacing at the end (no stretch for grid layout, just ensure layout is complete)

        # Update status
        count = len(media_files)
        self.status_label.setText(
            f"Showing {count} media file{'s' if count != 1 else ''}"
        )

    def _open_media(self, media_relative_path: str) -> None:
        """Request an in-application preview for a media file.

        Args:
            media_relative_path: Relative path to the media file.
        """
        full_path = self.engine.project.root / media_relative_path
        if full_path.exists():
            self.media_preview_requested.emit(media_relative_path)
        else:
            QMessageBox.warning(self, "File Not Found", f"Media file not found: {media_relative_path}")

    def _delete_media(self, media_relative_path: str) -> None:
        """Delete a media file from the project.

        Args:
            media_relative_path: Relative path to the media file.
        """
        try:
            self.media_manager.delete_media(media_relative_path)
            self.media_deleted.emit(media_relative_path)
            self._refresh_media_list()
        except (FileNotFoundError, RuntimeError) as error:
            QMessageBox.warning(self, "Delete Failed", f"Could not delete file: {error}")
            LOGGER.error("Media deletion failed: %s", error)

    def dragEnterEvent(self, event) -> None:
        """Handle drag enter event for media import."""
        mime_data = event.mimeData()
        if mime_data.hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        """Handle drop event for drag-and-drop media import.

        Accepts dropped files and imports them if they are supported media types.
        """
        mime_data = event.mimeData()
        if mime_data.hasUrls():
            for url in mime_data.urls():
                file_path = Path(url.toLocalFile())
                if file_path.is_file():
                    self._import_single_file(file_path)
            event.acceptProposedAction()
