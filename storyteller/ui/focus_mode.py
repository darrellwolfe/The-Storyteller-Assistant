from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class FocusModeOverlay(QWidget):
    exit_requested = Signal()
    settings_changed = Signal(dict)

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("focusModeOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._editor: QPlainTextEdit | None = None
        self._saved_cursor = None
        self._background_opacity = 78

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(28, 24, 28, 18)
        root_layout.setSpacing(14)

        self.writing_area = QWidget()
        self.writing_area.setObjectName("focusWritingArea")
        self.writing_layout = QHBoxLayout(self.writing_area)
        self.writing_layout.setContentsMargins(0, 0, 0, 0)
        self.writing_layout.setSpacing(0)

        self.paper = QWidget()
        self.paper.setObjectName("focusPaper")
        self.paper_layout = QVBoxLayout(self.paper)
        self.paper_layout.setContentsMargins(36, 32, 36, 32)
        self.writing_layout.addWidget(self.paper)
        root_layout.addWidget(self.writing_area, 1)

        self.read_aloud_slot = QWidget()
        self.read_aloud_slot.setObjectName("focusReadAloudSlot")
        self.read_aloud_slot_layout = QHBoxLayout(self.read_aloud_slot)
        self.read_aloud_slot_layout.setContentsMargins(8, 4, 8, 4)
        root_layout.addWidget(self.read_aloud_slot, 0, Qt.AlignmentFlag.AlignHCenter)

        controls = QWidget()
        controls.setObjectName("focusControlBar")
        controls_layout = QHBoxLayout(controls)
        controls_layout.setContentsMargins(14, 10, 14, 10)
        controls_layout.setSpacing(14)

        controls_layout.addWidget(QLabel("Width"))
        self.width_slider = QSlider(Qt.Orientation.Horizontal)
        self.width_slider.setRange(35, 95)
        self.width_slider.setAccessibleName("Focus Mode writing width")
        self.width_slider.setMinimumWidth(110)
        controls_layout.addWidget(self.width_slider)

        controls_layout.addWidget(QLabel("Text"))
        self.font_size_input = QSpinBox()
        self.font_size_input.setRange(10, 28)
        self.font_size_input.setSuffix(" pt")
        self.font_size_input.setAccessibleName("Focus Mode text size")
        controls_layout.addWidget(self.font_size_input)

        controls_layout.addWidget(QLabel("Position"))
        self.position_input = QComboBox()
        self.position_input.addItems(["Left", "Center", "Right"])
        self.position_input.setAccessibleName("Focus Mode writing position")
        controls_layout.addWidget(self.position_input)

        controls_layout.addWidget(QLabel("Background"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(35, 95)
        self.opacity_slider.setAccessibleName("Focus Mode background opacity")
        self.opacity_slider.setMinimumWidth(110)
        controls_layout.addWidget(self.opacity_slider)

        controls_layout.addStretch()
        self.exit_button = QPushButton("Exit Focus Mode  (F11 / Esc)")
        self.exit_button.clicked.connect(lambda: self.exit_requested.emit())
        controls_layout.addWidget(self.exit_button)
        root_layout.addWidget(controls, 0, Qt.AlignmentFlag.AlignHCenter)

        self.width_slider.valueChanged.connect(self._update_layout)
        self.font_size_input.valueChanged.connect(self._update_font_size)
        self.position_input.currentTextChanged.connect(self._update_position)
        self.opacity_slider.valueChanged.connect(self._update_opacity)

        self.hide()

    def show_editor(
        self,
        editor: QPlainTextEdit,
        settings: dict[str, Any],
    ) -> None:
        self._editor = editor
        # Reparenting a text widget can make Qt move its cursor to the start.
        # Retain the complete cursor state, including any selection.
        self._saved_cursor = editor.textCursor()
        for widget, value in (
            (
                self.width_slider,
                self._clamped_setting(
                    settings, "focus_mode_width", 72, 35, 95
                ),
            ),
            (
                self.font_size_input,
                self._clamped_setting(
                    settings, "focus_mode_font_size", 16, 10, 28
                ),
            ),
            (
                self.opacity_slider,
                self._clamped_setting(
                    settings, "focus_mode_opacity", 78, 35, 95
                ),
            ),
        ):
            widget.blockSignals(True)
            widget.setValue(value)
            widget.blockSignals(False)

        position = str(settings.get("focus_mode_position", "Center"))
        if position not in {"Left", "Center", "Right"}:
            position = "Center"
        self.position_input.blockSignals(True)
        self.position_input.setCurrentText(position)
        self.position_input.blockSignals(False)

        editor.setProperty("focusMode", True)
        editor.style().unpolish(editor)
        editor.style().polish(editor)
        self.paper_layout.addWidget(editor)
        self._update_position()
        self._update_font_size()
        self._update_opacity()
        self._update_layout()
        self.show()
        self.raise_()
        if self._saved_cursor is not None:
            editor.setTextCursor(self._saved_cursor)
        editor.setFocus()

    def attach_read_aloud(self, widget: QWidget) -> None:
        if widget.parent() is self.read_aloud_slot:
            return
        widget.setParent(self.read_aloud_slot)
        self.read_aloud_slot_layout.addWidget(widget)
        widget.setHidden(False)

    def detach_read_aloud(self, widget: QWidget) -> None:
        self.read_aloud_slot_layout.removeWidget(widget)
        widget.setParent(None)

    def release_editor(self) -> QPlainTextEdit | None:
        editor = self._editor
        if editor is None:
            return None
        self._saved_cursor = editor.textCursor()
        self.paper_layout.removeWidget(editor)
        if self._saved_cursor is not None:
            editor.setTextCursor(self._saved_cursor)
        editor.setProperty("focusMode", False)
        editor.style().unpolish(editor)
        editor.style().polish(editor)
        self._editor = None
        self._saved_cursor = None
        self.hide()
        return editor

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_layout()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            event.accept()
            self.exit_requested.emit()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        color = QColor(self.palette().window().color())
        color.setAlpha(round(255 * self._background_opacity / 100))
        painter.fillRect(self.rect(), color)
        super().paintEvent(event)

    def update_geometry(self, geometry) -> None:
        self.setGeometry(geometry)
        self._update_layout()

    @staticmethod
    def _clamped_setting(
        settings: dict[str, Any],
        key: str,
        default: int,
        minimum: int,
        maximum: int,
    ) -> int:
        try:
            value = int(settings.get(key, default))
        except (TypeError, ValueError):
            value = default
        return max(minimum, min(maximum, value))

    def _update_layout(self, _value: int | None = None) -> None:
        available_width = max(240, self.width() - 112)
        paper_width = max(320, round(available_width * self.width_slider.value() / 100))
        self.paper.setFixedWidth(min(available_width, paper_width))
        self._update_position()
        if self._editor is not None:
            self.settings_changed.emit(self.current_settings())
            self.update()

    def _update_font_size(self, _value: int | None = None) -> None:
        if self._editor is None:
            return
        font = QFont(self._editor.font())
        font.setPointSize(self.font_size_input.value())
        self._editor.setFont(font)
        self.settings_changed.emit(self.current_settings())

    def _update_position(self, _value: str | None = None) -> None:
        alignments = {
            "Left": Qt.AlignmentFlag.AlignLeft,
            "Center": Qt.AlignmentFlag.AlignHCenter,
            "Right": Qt.AlignmentFlag.AlignRight,
        }
        self.writing_layout.setAlignment(
            self.paper,
            alignments.get(
                self.position_input.currentText(),
                Qt.AlignmentFlag.AlignHCenter,
            ),
        )
        if self._editor is not None:
            self.settings_changed.emit(self.current_settings())

    def _update_opacity(self, value: int | None = None) -> None:
        self._background_opacity = (
            self.opacity_slider.value() if value is None else value
        )
        if self._editor is not None:
            self.settings_changed.emit(self.current_settings())
            self.update()

    def current_settings(self) -> dict[str, int | str]:
        return {
            "focus_mode_width": self.width_slider.value(),
            "focus_mode_font_size": self.font_size_input.value(),
            "focus_mode_position": self.position_input.currentText(),
            "focus_mode_opacity": self.opacity_slider.value(),
        }
