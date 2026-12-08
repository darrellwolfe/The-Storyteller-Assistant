from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


THEMES = ("Dark", "Light", "Sepia")

_DARK = {
    "background": "#121826",
    "surface": "#1A2233",
    "elevated": "#243047",
    "text": "#F5F1E8",
    "secondary": "#B9C0CC",
    "muted": "#7E8795",
    "border": "#324056",
    "control_border": "#6F7D91",
    "primary": "#1E2A44",
    "accent": "#D4A24C",
    "button_text": "#F5F1E8",
    "accent_text": "#121826",
    "focus": "#D4A24C",
    "selection": "rgba(212, 162, 76, 56)",
    "success": "#4FA36B",
    "warning": "#D9A43B",
    "error": "#C75C5C",
    "success_text": "#70C98A",
    "warning_text": "#E3B75E",
    "error_text": "#E59999",
    "tooltip_border": "#6F7D91",
}

_LIGHT = {
    "background": "#FAF7F0",
    "surface": "#FFFFFF",
    "elevated": "#F2EDE0",
    "text": "#1E2A44",
    "secondary": "#4B5563",
    "muted": "#6B7280",
    "border": "#D8DDE6",
    "control_border": "#7A8797",
    "primary": "#1E2A44",
    "accent": "#D4A24C",
    "button_text": "#FFFFFF",
    "accent_text": "#1E2A44",
    "focus": "#8A5E13",
    "selection": "rgba(212, 162, 76, 56)",
    "success": "#2E8B57",
    "warning": "#C78B1E",
    "error": "#B94A48",
    "success_text": "#216B43",
    "warning_text": "#805600",
    "error_text": "#A33333",
    "tooltip_border": "#7A8797",
}

_SEPIA = {
    "background": "#E8DFC9",
    "surface": "#FBF6E8",
    "elevated": "#EFE6CF",
    "text": "#463929",
    "secondary": "#675A46",
    "muted": "#786B56",
    "border": "#B1A589",
    "control_border": "#A99B7E",
    "primary": "#D8CBAA",
    "accent": "#9B6545",
    "button_text": "#463929",
    "accent_text": "#FFFFFF",
    "focus": "#9B6545",
    "selection": "rgba(155, 101, 69, 56)",
    "success": "#38774D",
    "warning": "#906514",
    "error": "#A94343",
    "success_text": "#28623D",
    "warning_text": "#76500B",
    "error_text": "#983A3A",
    "tooltip_border": "#9B8D70",
}


def _palette(colors: dict[str, str]) -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(colors["background"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(colors["surface"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(colors["elevated"]))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(colors["elevated"]))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(colors["primary"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(colors["button_text"]))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Link, QColor(colors["focus"]))
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.WindowText,
        QColor(colors["muted"]),
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.Text,
        QColor(colors["muted"]),
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.ButtonText,
        QColor(colors["muted"]),
    )

    highlight = QColor(colors["accent"])
    highlight.setAlpha(56)
    palette.setColor(QPalette.ColorRole.Highlight, highlight)
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(colors["text"]))
    return palette


def _rgba(color: str, alpha: int) -> str:
    value = QColor(color)
    return f"rgba({value.red()}, {value.green()}, {value.blue()}, {alpha})"


def _stylesheet(colors: dict[str, str]) -> str:
    success_background = _rgba(colors["success"], 36)
    warning_background = _rgba(colors["warning"], 36)
    error_background = _rgba(colors["error"], 36)

    return f"""
        QWidget {{
            color: {colors["text"]};
            font-family: "Segoe UI";
        }}
        QComboBox#themeSelector,
        QComboBox#themeSelector QAbstractItemView {{
            font-size: 14pt;
        }}
        QMainWindow, QDialog {{
            background-color: {colors["background"]};
        }}
        QMenuBar, QMenu, QToolBar {{
            background-color: {colors["surface"]};
            border: 0;
        }}
        QMenuBar::item:selected, QMenu::item:selected {{
            background-color: {colors["selection"]};
            color: {colors["text"]};
        }}
        QLabel, QCheckBox, QRadioButton {{
            background-color: transparent;
        }}
        QLineEdit, QPlainTextEdit, QTextEdit, QComboBox,
        QTreeWidget, QTableWidget {{
            background-color: {colors["surface"]};
            border: 1px solid {colors["control_border"]};
            border-radius: 8px;
            padding: 6px;
            selection-background-color: {colors["selection"]};
            selection-color: {colors["text"]};
        }}
        QPlainTextEdit#storyEditor[focusMode="true"] {{
            background-color: transparent;
            border: 0;
            padding: 0;
        }}
        QWidget#focusPaper, QWidget#focusControlBar {{
            background-color: {colors["surface"]};
            border: 1px solid {colors["control_border"]};
            border-radius: 12px;
        }}
        QWidget#focusWritingArea {{
            background-color: transparent;
        }}
        QLabel#analysisIntro {{
            font-size: 13px;
            padding: 4px 2px 10px 2px;
        }}
        QLabel#analysisStepHeading {{
            font-size: 14px;
            font-weight: 700;
            color: {colors["focus"]};
            margin-top: 5px;
        }}
        QWidget#analysisSetupCard {{
            background-color: {colors["elevated"]};
            border: 1px solid {colors["border"]};
            border-radius: 10px;
            padding: 8px;
        }}
        QPushButton#analysisPreset:checked {{
            background-color: {colors["accent"]};
            color: {colors["accent_text"]};
            border: 2px solid {colors["focus"]};
            font-weight: 700;
        }}
        QLabel#analysisStatus {{
            border-radius: 7px;
            padding: 8px;
            font-size: 12px;
        }}
        QLabel#analysisStatus[status="neutral"] {{
            color: {colors["secondary"]};
            background-color: {colors["elevated"]};
        }}
        QGraphicsView#timelineGraphic {{
            background-color: {colors["background"]};
            border: 1px solid {colors["control_border"]};
            border-radius: 8px;
        }}
        QPushButton#timelineMode:checked {{
            background-color: {colors["accent"]};
            color: {colors["accent_text"]};
            border: 2px solid {colors["focus"]};
            font-weight: 700;
        }}
        QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus,
        QComboBox:focus, QTreeWidget:focus, QTableWidget:focus {{
            border: 2px solid {colors["focus"]};
        }}
        QComboBox QAbstractItemView {{
            background-color: {colors["surface"]};
            border: 1px solid {colors["control_border"]};
            selection-background-color: {colors["selection"]};
            selection-color: {colors["text"]};
        }}
        QPushButton {{
            background-color: {colors["primary"]};
            color: {colors["button_text"]};
            border: 1px solid {colors["control_border"]};
            border-radius: 8px;
            padding: 7px 12px;
        }}
        QPushButton:hover {{
            background-color: {colors["elevated"]};
            border-color: {colors["accent"]};
            color: {colors["text"]};
        }}
        QPushButton:pressed {{
            background-color: {colors["accent"]};
            color: {colors["accent_text"]};
        }}
        QPushButton:focus {{
            border: 2px solid {colors["focus"]};
        }}
        QPushButton[accent="true"] {{
            background-color: {colors["accent"]};
            color: {colors["accent_text"]};
            border: 1px solid {colors["focus"]};
        }}
        QPushButton[accent="true"]:hover {{
            background-color: {colors["accent"]};
            border: 2px solid {colors["focus"]};
        }}
        QPushButton:disabled {{
            background-color: {colors["elevated"]};
            color: {colors["secondary"]};
            border-color: {colors["border"]};
        }}
        QTabWidget::pane {{
            background-color: {colors["surface"]};
            border: 1px solid {colors["border"]};
            border-radius: 10px;
        }}
        QTabBar::tab {{
            background-color: {colors["surface"]};
            border: 1px solid {colors["border"]};
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            padding: 8px 12px;
        }}
        QTabBar::tab:selected {{
            background-color: {colors["elevated"]};
            color: {colors["focus"]};
            border-bottom: 2px solid {colors["focus"]};
        }}
        QHeaderView::section {{
            background-color: {colors["elevated"]};
            border: 1px solid {colors["border"]};
            padding: 6px;
        }}
        QTreeWidget::item:selected, QTableWidget::item:selected {{
            background-color: {colors["selection"]};
            color: {colors["text"]};
        }}
        QToolTip {{
            background-color: {colors["elevated"]};
            color: {colors["text"]};
            border: 1px solid {colors["tooltip_border"]};
            border-radius: 6px;
            padding: 5px;
        }}
        QLabel[status="success"] {{
            color: {colors["success_text"]};
            background-color: {success_background};
            border-radius: 6px;
            padding: 3px 6px;
        }}
        QLabel[status="warning"] {{
            color: {colors["warning_text"]};
            background-color: {warning_background};
            border-radius: 6px;
            padding: 3px 6px;
        }}
        QLabel[status="error"] {{
            color: {colors["error_text"]};
            background-color: {error_background};
            border-radius: 6px;
            padding: 3px 6px;
        }}
    """


def apply_theme(theme_name: str) -> None:
    application = QApplication.instance()
    if application is None:
        return
    application.setStyle("Fusion")

    normalized = theme_name.strip().casefold()
    if normalized == "light":
        colors = _LIGHT
    elif normalized == "sepia":
        colors = _SEPIA
    else:
        colors = _DARK

    application.setPalette(_palette(colors))
    application.setStyleSheet(_stylesheet(colors))
