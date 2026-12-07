from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QComboBox


class CheckableComboBox(QComboBox):
    def __init__(self, placeholder: str):
        super().__init__()
        self._keep_popup_open = False
        self.setModel(QStandardItemModel(self))
        self.setEditable(True)
        self.lineEdit().setReadOnly(True)
        self.lineEdit().setPlaceholderText(placeholder)
        self.view().pressed.connect(self._toggle_item)
        self.model().itemChanged.connect(self._update_display)

    def set_options(self, options: Iterable[str], selected: Iterable[str] = ()) -> None:
        selected_values = [value.strip() for value in selected if value and value.strip()]
        selected_keys = {value.casefold() for value in selected_values}
        unique_options: dict[str, str] = {}
        for value in [*options, *selected_values]:
            normalized = value.strip()
            if normalized:
                unique_options.setdefault(normalized.casefold(), normalized)

        model = self.model()
        model.blockSignals(True)
        model.clear()
        for key, value in sorted(unique_options.items(), key=lambda item: item[1].casefold()):
            item = QStandardItem(value)
            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsUserCheckable
            )
            item.setData(
                Qt.CheckState.Checked if key in selected_keys else Qt.CheckState.Unchecked,
                Qt.ItemDataRole.CheckStateRole,
            )
            model.appendRow(item)
        model.blockSignals(False)
        self._update_display()

    def selected_values(self) -> list[str]:
        return [
            self.model().item(index).text()
            for index in range(self.model().rowCount())
            if self.model().item(index).checkState() == Qt.CheckState.Checked
        ]

    def hidePopup(self) -> None:
        if self._keep_popup_open:
            self._keep_popup_open = False
            return
        super().hidePopup()

    def showPopup(self) -> None:
        self._keep_popup_open = False
        super().showPopup()

    def _toggle_item(self, index) -> None:
        item = self.model().itemFromIndex(index)
        if item is None:
            return
        next_state = (
            Qt.CheckState.Unchecked
            if item.checkState() == Qt.CheckState.Checked
            else Qt.CheckState.Checked
        )
        item.setCheckState(next_state)
        self._keep_popup_open = True

    def _update_display(self, _item=None) -> None:
        self.lineEdit().setText(", ".join(self.selected_values()))
