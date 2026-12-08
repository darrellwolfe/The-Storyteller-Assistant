import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from storyteller.ui.metadata_controls import CheckableComboBox


@pytest.fixture(scope="module")
def application():
    return QApplication.instance() or QApplication([])


def test_checkable_dropdown_supports_multiple_selected_values(application):
    combo = CheckableComboBox("Select characters")
    combo.set_options(["Sarah", "David"])
    combo.show()
    application.processEvents()
    QTest.mousePress(
        combo.lineEdit(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        combo.lineEdit().rect().center(),
    )
    application.processEvents()
    assert not combo.view().isVisible()
    QTest.mouseRelease(
        combo.lineEdit(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        combo.lineEdit().rect().center(),
    )
    application.processEvents()
    assert combo.view().isVisible()
    assert combo.view().visualRect(combo.model().index(0, 0)).height() >= 30

    view = combo.view()
    for row in (0, 1):
        index = combo.model().index(row, 0)
        QTest.mouseClick(
            view.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            view.visualRect(index).center(),
        )
        application.processEvents()

    assert set(combo.selected_values()) == {"Sarah", "David"}
    assert combo.lineEdit().text() == "David, Sarah"
    assert view.isVisible()
    combo.close()


def test_checkable_dropdown_preserves_checks_during_option_refresh(application):
    combo = CheckableComboBox("Select characters")
    combo.set_options(["Sarah", "David"], ["Sarah"])

    combo.set_options(["Sarah", "David", "Mara"])

    assert combo.selected_values() == ["Sarah"]
    assert combo.lineEdit().text() == "Sarah"

    combo.set_options(["Sarah", "David", "Mara"], [])

    assert combo.selected_values() == []
    assert combo.lineEdit().text() == ""
    combo.close()
