from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


THEMES = ("Light", "Dark", "Sepia")


def _palette(
    window: str,
    base: str,
    alternate: str,
    text: str,
    button: str,
    highlight: str,
    highlighted_text: str,
) -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(window))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(text))
    palette.setColor(QPalette.ColorRole.Base, QColor(base))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(alternate))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(base))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(text))
    palette.setColor(QPalette.ColorRole.Text, QColor(text))
    palette.setColor(QPalette.ColorRole.Button, QColor(button))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(text))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Link, QColor(highlight))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(highlight))
    palette.setColor(
        QPalette.ColorRole.HighlightedText,
        QColor(highlighted_text),
    )
    return palette


def apply_theme(theme_name: str) -> None:
    application = QApplication.instance()
    if application is None:
        return
    application.setStyle("Fusion")

    normalized = theme_name.strip().casefold()
    if normalized == "dark":
        palette = _palette(
            "#202124",
            "#2b2d31",
            "#34363b",
            "#e8eaed",
            "#34363b",
            "#5b8def",
            "#ffffff",
        )
        stylesheet = """
            QToolTip { border: 1px solid #6f747d; }
            QLineEdit, QPlainTextEdit, QComboBox, QTreeWidget, QTableWidget {
                border: 1px solid #55585f;
            }
            QPushButton { border: 1px solid #60646b; padding: 4px 8px; }
            QPushButton:hover { background-color: #3b3e44; }
            QTabWidget::pane { border: 1px solid #55585f; }
        """
    elif normalized == "sepia":
        palette = _palette(
            "#e8dfc9",
            "#fbf6e8",
            "#efe6cf",
            "#463929",
            "#d8cbaa",
            "#9b6545",
            "#ffffff",
        )
        stylesheet = """
            QToolTip { border: 1px solid #9b8d70; }
            QLineEdit, QPlainTextEdit, QComboBox, QTreeWidget, QTableWidget {
                border: 1px solid #b1a589;
            }
            QPushButton { border: 1px solid #a99b7e; padding: 4px 8px; }
            QPushButton:hover { background-color: #e0d3b2; }
            QTabWidget::pane { border: 1px solid #b1a589; }
        """
    else:
        palette = _palette(
            "#f2f3f5",
            "#ffffff",
            "#f7f8fa",
            "#202124",
            "#e8eaed",
            "#4c75b9",
            "#ffffff",
        )
        stylesheet = """
            QToolTip { border: 1px solid #aeb3ba; }
            QLineEdit, QPlainTextEdit, QComboBox, QTreeWidget, QTableWidget {
                border: 1px solid #ccd0d5;
            }
            QPushButton { border: 1px solid #c1c5ca; padding: 4px 8px; }
            QPushButton:hover { background-color: #dde2e8; }
            QTabWidget::pane { border: 1px solid #ccd0d5; }
        """

    application.setPalette(palette)
    application.setStyleSheet(stylesheet)
