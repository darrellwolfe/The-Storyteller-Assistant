from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QEvent, QSize, QTimer, Qt
from PySide6.QtGui import QMouseEvent, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QComboBox


class CheckableComboBox(QComboBox):
    def __init__(self, placeholder: str):
        super().__init__()
        self._keep_popup_open = False
        self._item_model = QStandardItemModel(self)
        self.setModel(self._item_model)
        self.setEditable(True)
        line_edit = self.lineEdit()
        if line_edit is None:
            raise RuntimeError("Editable combo box did not create a line editor.")
        self._line_edit = line_edit
        self._line_edit.setReadOnly(True)
        self._line_edit.setPlaceholderText(placeholder)
        self._line_edit.installEventFilter(self)
        self.setMaxVisibleItems(8)
        self.view().setMinimumHeight(36)
        self.view().setMaximumHeight(290)
        self.view().pressed.connect(self._toggle_item)
        self._item_model.itemChanged.connect(self._update_display)

    def set_options(
        self,
        options: Iterable[str],
        selected: Iterable[str] | None = None,
    ) -> None:
        if selected is None:
            selected = self.selected_values()
        selected_values = [value.strip() for value in selected if value and value.strip()]
        selected_keys = {value.casefold() for value in selected_values}
        unique_options: dict[str, str] = {}
        for value in [*options, *selected_values]:
            normalized = value.strip()
            if normalized:
                unique_options.setdefault(normalized.casefold(), normalized)

        self._item_model.blockSignals(True)
        self._item_model.clear()
        for key, value in sorted(unique_options.items(), key=lambda item: item[1].casefold()):
            item = QStandardItem(value)
            item.setSizeHint(QSize(0, 34))
            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsUserCheckable
            )
            item.setData(
                Qt.CheckState.Checked if key in selected_keys else Qt.CheckState.Unchecked,
                Qt.ItemDataRole.CheckStateRole,
            )
            self._item_model.appendRow(item)
        self._item_model.blockSignals(False)
        self._update_display()
        self._refresh_popup_layout()

    def selected_values(self) -> list[str]:
        return [
            item.text()
            for index in range(self._item_model.rowCount())
            if (item := self._item_model.item(index)) is not None
            and item.checkState() == Qt.CheckState.Checked
        ]

    def eventFilter(self, watched, event) -> bool:
        if (
            watched is self._line_edit
            and isinstance(event, QMouseEvent)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            if event.type() == QEvent.Type.MouseButtonPress:
                return True
            if event.type() == QEvent.Type.MouseButtonRelease:
                self.showPopup()
                return True
        return super().eventFilter(watched, event)

    def hidePopup(self) -> None:
        if self._keep_popup_open:
            self._keep_popup_open = False
            return
        super().hidePopup()

    def showPopup(self) -> None:
        self._keep_popup_open = False
        self._refresh_popup_layout()
        super().showPopup()
        QTimer.singleShot(0, self._refresh_popup_layout)

    def _toggle_item(self, index) -> None:
        item = self._item_model.itemFromIndex(index)
        if item is None:
            return
        next_state = (
            Qt.CheckState.Unchecked
            if item.checkState() == Qt.CheckState.Checked
            else Qt.CheckState.Checked
        )
        item.setCheckState(next_state)
        self._keep_popup_open = True
        QTimer.singleShot(0, self._update_display)

    def _update_display(self) -> None:
        self._line_edit.setText(", ".join(self.selected_values()))

    def _refresh_popup_layout(self) -> None:
        self.view().doItemsLayout()
        self.view().updateGeometries()
