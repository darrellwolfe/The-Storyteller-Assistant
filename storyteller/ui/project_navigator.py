from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QItemSelectionModel, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QMenu, QTreeWidget, QTreeWidgetItem

from storyteller.models.project import PRESET_ENTITY_TYPES, StoryEntity
from storyteller.engine.media_manager import MEDIA_TYPES


class ProjectNavigator(QTreeWidget):
    entity_selected = Signal(object)
    entities_selected = Signal(list)  # New signal for multi-selection
    move_requested = Signal(str, str)
    reclassify_requested = Signal(list, str)
    reorder_requested = Signal(str, list)
    rename_requested = Signal(str)
    copy_requested = Signal(str)
    delete_requested = Signal(str)
    new_folder_requested = Signal()
    media_import_requested = Signal(str)
    media_selected = Signal(str)
    media_navigation_requested = Signal(int)

    def __init__(self):
        super().__init__()
        self.project_root: Path | None = None
        self.setHeaderLabel("Project")
        self.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.setDropIndicatorShown(True)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropOverwriteMode(False)
        self.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.currentItemChanged.connect(self._selection_changed)
        self._last_selected_item: QTreeWidgetItem | None = None

    def rebuild(
        self,
        project_root: Path,
        entities: list[StoryEntity],
        visible_paths: set[Path] | None = None,
    ) -> None:
        selected_path = self._path_for_item(self.currentItem())
        signal_blocker = QSignalBlocker(self)
        self.project_root = project_root.resolve()
        self.clear()
        self.setHeaderLabel(self.project_root.name)
        self.setDragEnabled(visible_paths is None)

        entity_by_path = {entity.path.resolve(): entity for entity in entities}
        visible = {path.resolve() for path in visible_paths} if visible_paths is not None else None
        for directory in sorted(
            (path for path in self.project_root.iterdir() if path.is_dir() and path.name != ".storyteller"),
            key=lambda path: path.name.casefold(),
        ):
            if visible is not None and not self._directory_has_visible_content(directory, visible):
                continue
            item = QTreeWidgetItem([directory.name])
            item.setData(0, Qt.ItemDataRole.UserRole, str(directory))
            item.setData(0, Qt.ItemDataRole.UserRole + 1, "folder")
            self.addTopLevelItem(item)
            self._add_directory(directory, item, entity_by_path, visible)
        root_files = [
            path
            for path in self.project_root.iterdir()
            if path.is_file()
            and path.name != "storyteller.json"
            and (visible is None or path.resolve() in visible)
        ]
        root_files.sort(key=lambda path: self._file_sort_key(path, entity_by_path))
        for file_path in root_files:
            self._add_file(file_path, None, entity_by_path)
        if selected_path is not None:
            selected = self._find_item(selected_path)
            if selected is not None:
                self.setCurrentItem(selected)
        del signal_blocker

    def selected_folder(self) -> Path | None:
        if self.project_root is None:
            return None
        item = self.currentItem()
        if item is None:
            return self.project_root
        path = self._path_for_item(item)
        if path is None:
            return self.project_root
        if item.data(0, Qt.ItemDataRole.UserRole + 1) == "folder":
            return path
        return path.parent

    def select_path(self, path: Path) -> bool:
        item = self._find_item(path.resolve())
        if item is None:
            return False
        blocker = QSignalBlocker(self)
        self.setCurrentItem(item)
        del blocker
        selected_path = self._path_for_item(item)
        if selected_path is not None:
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "media":
                self.media_selected.emit(str(selected_path))
                return True
            self.entity_selected.emit(selected_path)
            self.entities_selected.emit(self.get_selected_entity_paths())
        return True

    def _show_context_menu(self, position) -> None:
        item = self.itemAt(position)
        if item is None:
            menu = QMenu(self)
            menu.addAction("New Folder...", self.new_folder_requested.emit)
            menu.exec(self.viewport().mapToGlobal(position))
            return

        path = self._path_for_item(item)
        item_type = item.data(0, Qt.ItemDataRole.UserRole + 1)
        if path is None:
            return

        menu = QMenu(self)
        menu.addAction("Rename...", lambda: self.rename_requested.emit(str(path)))
        menu.addAction("Copy", lambda: self.copy_requested.emit(str(path)))
        menu.addSeparator()
        menu.addAction("Delete", lambda: self.delete_requested.emit(str(path)))

        selected_paths = self.get_selected_entity_paths()
        if not item.isSelected():
            selected_paths = [path]
        if item_type == "entity" and len(selected_paths) > 1:
            reclassify_menu = menu.addMenu("Reclassify Type")
            for entity_type in PRESET_ENTITY_TYPES:
                label = entity_type.capitalize()
                reclassify_menu.addAction(
                    label,
                    lambda checked=False, selected_type=entity_type: self.reclassify_requested.emit(
                        [str(selected_path) for selected_path in selected_paths],
                        selected_type,
                    ),
                )
        elif item_type == "entity":
            reclassify_menu = menu.addMenu("Reclassify Type")
            for entity_type in PRESET_ENTITY_TYPES:
                label = entity_type.capitalize()
                reclassify_menu.addAction(
                    label,
                    lambda checked=False, selected_type=entity_type: self.reclassify_requested.emit(
                        [str(path)],
                        selected_type,
                    ),
                )

        move_menu = menu.addMenu("Move to")
        batch_move_paths = (
            [
                self._path_for_item(selected)
                for selected in self.selectedItems()
                if self._path_for_item(selected) is not None
            ]
            if item.isSelected()
            else [path]
        )
        if len(batch_move_paths) <= 1:
            batch_move_paths = [path]

        move_menu.addAction(
            "Project Root",
            lambda: [
                self.move_requested.emit(str(source_path), str(self.project_root))
                for source_path in batch_move_paths
            ],
        )
        if item_type == "folder":
            candidates = [
                folder
                for folder in sorted(
                    self.project_root.rglob("*"),
                    key=lambda candidate: candidate.as_posix().casefold(),
                )
                if folder.is_dir()
                and folder.name != ".storyteller"
                and folder.resolve() != path.resolve()
                and not path.resolve() in folder.resolve().parents
            ]
        else:
            candidates = [
                folder
                for folder in sorted(
                    self.project_root.rglob("*"),
                    key=lambda candidate: candidate.as_posix().casefold(),
                )
                if folder.is_dir() and folder.name != ".storyteller"
            ]
        for folder in candidates:
            relative = folder.relative_to(self.project_root).as_posix()
            move_menu.addAction(
                relative,
                lambda checked=False, destination=str(folder): [
                    self.move_requested.emit(str(source_path), destination)
                    for source_path in batch_move_paths
                ],
            )
        menu.exec(self.viewport().mapToGlobal(position))

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)
        if event.isAccepted():
            event.acceptProposedAction()

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def _handle_internal_drop(self, event) -> None:
        if event.mimeData().hasUrls():
            imported = 0
            for url in event.mimeData().urls():
                source = Path(url.toLocalFile())
                if source.is_file() and source.suffix.casefold() in {
                    extension
                    for extensions in MEDIA_TYPES.values()
                    for extension in extensions
                }:
                    self.media_import_requested.emit(str(source))
                    imported += 1
            if imported:
                event.acceptProposedAction()
                return
            event.ignore()
            return
        self._handle_internal_drop(event)

    def dropEvent(self, event) -> None:
        # Get all selected items (supports multi-select batch operations)
        selected_items = self.selectedItems()
        if (
            self.project_root is None
            or not selected_items
            or all(
                item.data(0, Qt.ItemDataRole.UserRole + 1)
                not in {"entity", "file", "media", "folder"}
                for item in selected_items
            )
        ):
            event.ignore()
            return

        # Get paths for all selected items
        source_paths = []
        for item in selected_items:
            path = self._path_for_item(item)
            if path is not None:
                source_paths.append(path)
        
        if not source_paths:
            event.ignore()
            return

        target = self.itemAt(event.position().toPoint())
        indicator = self.dropIndicatorPosition()
        target_type = target.data(0, Qt.ItemDataRole.UserRole + 1) if target else None

        # Handle batch moves to folder or parent directory
        if target_type == "entity":
            # Moving multiple items to same location as target entity
            target_path = self._path_for_item(target)
            if target_path is None:
                event.ignore()
                return
            
            source_parent = selected_items[0].parent()
            target_parent = target.parent()
            
            # If all selected items are entities in same folder and target is entity in same folder
            if (
                all(
                    item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
                    and item.parent() == source_parent
                    for item in selected_items
                )
                and target_type == "entity"
                and self._directory_path(source_parent) == self._directory_path(target_parent)
            ):
                # Reorder within same folder
                siblings = self._entity_sibling_paths(source_parent)
                for source_path in source_paths:
                    if source_path in siblings:
                        siblings.remove(source_path)
                
                target_path_obj = self._path_for_item(target)
                insert_at = siblings.index(target_path_obj) if target_path_obj in siblings else len(siblings)
                if indicator == QTreeWidget.DropIndicatorPosition.BelowItem:
                    insert_at += 1
                
                # Insert all selected paths at the target position
                for i, source_path in enumerate(source_paths):
                    siblings.insert(insert_at + i, source_path)
                
                self.reorder_requested.emit(
                    str(self._directory_path(source_parent)),
                    [str(path) for path in siblings],
                )
            else:
                # Move multiple items to target's parent directory
                target_dir = self._directory_path(target_parent)
                for source_path in source_paths:
                    self.move_requested.emit(str(source_path), str(target_dir))
        
        elif target_type == "folder" and indicator == QTreeWidget.DropIndicatorPosition.OnItem:
            # Moving all selected items to target folder
            target_path = self._path_for_item(target)
            if target_path is None:
                event.ignore()
                return
            for source_path in source_paths:
                self.move_requested.emit(str(source_path), str(target_path))
        
        elif target is None and indicator == QTreeWidget.DropIndicatorPosition.OnViewport:
            # Moving to project root
            for source_path in source_paths:
                if source_path.parent == self.project_root:
                    continue
                self.move_requested.emit(str(source_path), str(self.project_root))
        else:
            event.ignore()
            return

        event.acceptProposedAction()

    def _add_directory(
        self,
        directory: Path,
        parent_item: QTreeWidgetItem,
        entities: dict[Path, StoryEntity],
        visible_paths: set[Path] | None,
    ) -> bool:
        child_dirs = sorted(
            (path for path in directory.iterdir() if path.is_dir() and path.name != ".storyteller"),
            key=lambda path: path.name.casefold(),
        )
        child_files = [
            path
            for path in directory.iterdir()
            if path.is_file()
            and path.name != "storyteller.json"
            and path.suffix.casefold() in {".md", ".markdown"}
            and (visible_paths is None or path.resolve() in visible_paths)
        ]
        if visible_paths is None:
            child_files.extend(
                path
                for path in directory.iterdir()
                if path.is_file()
                and path.name != "storyteller.json"
                and path.suffix.casefold() not in {".md", ".markdown"}
            )
        child_files.sort(key=lambda path: self._file_sort_key(path, entities))

        for child_directory in child_dirs:
            has_visible_content = self._directory_has_visible_content(
                child_directory, visible_paths
            )
            if visible_paths is not None and not has_visible_content:
                continue
            child_item = QTreeWidgetItem([child_directory.name])
            child_item.setData(0, Qt.ItemDataRole.UserRole, str(child_directory))
            child_item.setData(0, Qt.ItemDataRole.UserRole + 1, "folder")
            parent_item.addChild(child_item)
            self._add_directory(child_directory, child_item, entities, visible_paths)
        for file_path in child_files:
            self._add_file(file_path, parent_item, entities)
        return bool(child_dirs or child_files)

    def _directory_has_visible_content(self, directory: Path, visible_paths: set[Path] | None) -> bool:
        if visible_paths is None:
            return True
        for path in directory.rglob("*"):
            if path.is_dir() and path.name == ".storyteller":
                continue
            if path.is_file() and path.resolve() in visible_paths:
                return True
        return False

    def _add_file(
        self,
        path: Path,
        parent_item: QTreeWidgetItem | None,
        entities: dict[Path, StoryEntity],
    ) -> None:
        entity = entities.get(path.resolve())
        label = entity.title if entity else path.name
        item = QTreeWidgetItem([label])
        item.setData(0, Qt.ItemDataRole.UserRole, str(path))
        if entity:
            item_type = "entity"
        elif path.suffix.casefold() in {
            extension
            for extensions in MEDIA_TYPES.values()
            for extension in extensions
        }:
            item_type = "media"
        else:
            item_type = "file"
        item.setData(0, Qt.ItemDataRole.UserRole + 1, item_type)
        if parent_item is None:
            self.addTopLevelItem(item)
        else:
            parent_item.addChild(item)

    @staticmethod
    def _file_sort_key(path: Path, entities: dict[Path, StoryEntity]) -> tuple:
        entity = entities.get(path.resolve())
        if entity is None:
            return (1, 0, path.name.casefold())
        order = entity.metadata.get("sort_order")
        if isinstance(order, bool):
            order = None
        try:
            numeric_order = int(order) if order is not None else None
        except (TypeError, ValueError):
            numeric_order = None
        if numeric_order is None:
            return (1, 0, entity.title.casefold(), path.name.casefold())
        return (0, numeric_order, entity.title.casefold(), path.name.casefold())

    def _entity_sibling_paths(self, parent: QTreeWidgetItem | None) -> list[Path]:
        if parent is None:
            items = [self.topLevelItem(index) for index in range(self.topLevelItemCount())]
        else:
            items = [parent.child(index) for index in range(parent.childCount())]
        return [
            path
            for item in items
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
            and (path := self._path_for_item(item)) is not None
        ]

    def _directory_path(self, item: QTreeWidgetItem | None) -> Path:
        if item is None:
            if self.project_root is None:
                raise RuntimeError("No project is open.")
            return self.project_root
        path = self._path_for_item(item)
        if path is None:
            if self.project_root is None:
                raise RuntimeError("No project is open.")
            return self.project_root
        if item.data(0, Qt.ItemDataRole.UserRole + 1) == "folder":
            return path
        return path.parent

    @staticmethod
    def _path_for_item(item: QTreeWidgetItem | None) -> Path | None:
        if item is None:
            return None
        value = item.data(0, Qt.ItemDataRole.UserRole)
        return Path(value) if value else None

    def _find_item(self, path: Path) -> QTreeWidgetItem | None:
        def find(parent: QTreeWidgetItem | None) -> QTreeWidgetItem | None:
            count = self.topLevelItemCount() if parent is None else parent.childCount()
            for index in range(count):
                item = self.topLevelItem(index) if parent is None else parent.child(index)
                if self._path_for_item(item) == path:
                    return item
                result = find(item)
                if result is not None:
                    return result
            return None

        return find(None)

    def _selection_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if current is None:
            self.entity_selected.emit(None)
            self.entities_selected.emit([])
            return
        item_type = current.data(0, Qt.ItemDataRole.UserRole + 1)
        if item_type == "media":
            path = self._path_for_item(current)
            if path is not None:
                self.media_selected.emit(str(path))
            return
        if item_type == "folder":
            path = self._path_for_item(current)
            self.entity_selected.emit(path)
            self.entities_selected.emit([])
            return
        if item_type != "entity":
            self.entity_selected.emit(None)
            self.entities_selected.emit([])
            return

        self.entity_selected.emit(self._path_for_item(current))
        
        # Emit list of all selected entities
        selected_paths = self.get_selected_entity_paths()
        self.entities_selected.emit(selected_paths)

    def get_selected_entity_paths(self) -> list[Path]:
        """Get all currently selected entity paths.
        
        Returns only items marked as "entity", not folders.
        """
        selected_paths = []
        for item in self.selectedItems():
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity":
                path = self._path_for_item(item)
                if path is not None:
                    selected_paths.append(path)
        return selected_paths

    def get_selected_items(self) -> list[QTreeWidgetItem]:
        """Get all currently selected tree items."""
        return self.selectedItems()

    def clear_selection(self) -> None:
        """Clear all selections."""
        self.clearSelection()
        self._last_selected_item = None

    def select_range(
        self,
        start_item: QTreeWidgetItem,
        end_item: QTreeWidgetItem,
        preserve_existing: bool = False,
    ) -> None:
        """Select all items between start and end (inclusive).
        
        Uses visual tree order to determine range.
        
        Args:
            start_item: The starting item.
            end_item: The ending item.
        """
        all_items = self._get_all_tree_items()
        
        try:
            start_idx = all_items.index(start_item)
            end_idx = all_items.index(end_item)
        except ValueError:
            return

        if start_idx > end_idx:
            start_idx, end_idx = end_idx, start_idx

        signal_blocker = QSignalBlocker(self)
        if not preserve_existing:
            self.clearSelection()
        for item in all_items[start_idx : end_idx + 1]:
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity":
                self.selectionModel().select(
                    self.indexFromItem(item),
                    QItemSelectionModel.SelectionFlag.Select,
                )
        self.selectionModel().setCurrentIndex(
            self.indexFromItem(end_item),
            QItemSelectionModel.SelectionFlag.NoUpdate,
        )
        del signal_blocker
        
        # Trigger selection change signal
        self._selection_changed(end_item, None)

    def _get_all_tree_items(self) -> list[QTreeWidgetItem]:
        """Get all tree items in visual order (depth-first traversal).
        
        Returns:
            List of all QTreeWidgetItem objects in tree order.
        """
        all_items = []
        
        def traverse(parent_item: QTreeWidgetItem | None) -> None:
            count = self.topLevelItemCount() if parent_item is None else parent_item.childCount()
            for idx in range(count):
                item = self.topLevelItem(idx) if parent_item is None else parent_item.child(idx)
                if item is not None:
                    all_items.append(item)
                    traverse(item)
        
        traverse(None)
        return all_items

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Handle mouse clicks with multi-select support.
        
        Implements Windows-style selection:
        - Single click: select item
        - Ctrl+click: add/remove item from selection
        - Shift+click: select range from last selected item
        """
        item = self.itemAt(event.position().toPoint())
        
        if item is None:
            super().mousePressEvent(event)
            return

        # Only apply multi-select to entity items, not folders
        item_type = item.data(0, Qt.ItemDataRole.UserRole + 1)

        modifiers = event.modifiers()
        if (
            modifiers & Qt.KeyboardModifier.ControlModifier
            and modifiers & Qt.KeyboardModifier.ShiftModifier
        ):
            # Ctrl+Shift+click: extend the existing selection from the anchor.
            if item_type == "entity":
                if self._last_selected_item is None:
                    self._last_selected_item = item
                    self.selectionModel().select(
                        self.indexFromItem(item),
                        QItemSelectionModel.SelectionFlag.Select,
                    )
                    self.selectionModel().setCurrentIndex(
                        self.indexFromItem(item),
                        QItemSelectionModel.SelectionFlag.NoUpdate,
                    )
                    self._selection_changed(item, None)
                else:
                    self.select_range(
                        self._last_selected_item,
                        item,
                        preserve_existing=True,
                    )
                return
        elif modifiers & Qt.KeyboardModifier.ControlModifier:
            # Ctrl+click: toggle selection
            if item_type == "entity":
                item.setSelected(not item.isSelected())
                self._last_selected_item = item
                self._selection_changed(item, None)
                return
        elif modifiers & Qt.KeyboardModifier.ShiftModifier:
            # Shift+click: select range
            if item_type == "entity" and self._last_selected_item is not None:
                self.select_range(self._last_selected_item, item)
                return
        else:
            # Regular click: single selection
            self._last_selected_item = item

        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:
        current = self.currentItem()
        if (
            current is not None
            and current.data(0, Qt.ItemDataRole.UserRole + 1) == "media"
            and not event.modifiers()
        ):
            if event.key() == Qt.Key.Key_Left:
                self.media_navigation_requested.emit(-1)
                event.accept()
                return
            if event.key() == Qt.Key.Key_Right:
                self.media_navigation_requested.emit(1)
                event.accept()
                return
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            item = self.currentItem()
            path = self._path_for_item(item)
            if item is not None and path is not None:
                if event.key() == Qt.Key.Key_Left:
                    parent = path.parent
                    destination = (
                        parent.parent
                        if parent != self.project_root
                        else self.project_root
                    )
                    if destination != parent:
                        self.move_requested.emit(str(path), str(destination))
                        event.accept()
                        return
                if event.key() == Qt.Key.Key_Right:
                    parent = path.parent
                    candidates = [
                        candidate
                        for candidate in sorted(
                            parent.iterdir(),
                            key=lambda value: value.name.casefold(),
                        )
                        if candidate.is_dir() and candidate.name != ".storyteller"
                    ]
                    if candidates:
                        source_index = next(
                            (
                                index
                                for index, candidate in enumerate(candidates)
                                if candidate.resolve() == path.resolve()
                            ),
                            -1,
                        )
                        folder_index = source_index - 1
                        if source_index == -1:
                            folder_index = len(candidates) - 1
                        if folder_index >= 0:
                            destination = candidates[folder_index]
                            self.move_requested.emit(str(path), str(destination))
                            event.accept()
                            return
        super().keyPressEvent(event)

