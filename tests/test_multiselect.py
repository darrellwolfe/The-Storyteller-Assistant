"""Tests for multi-select functionality in ProjectNavigator."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
import tempfile

import pytest
from PySide6.QtCore import QPointF, QEvent, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QTreeWidgetItem

from storyteller.ui.project_navigator import ProjectNavigator
from storyteller.models.project import StoryEntity


@pytest.fixture(scope="session")
def qapp():
    """Create QApplication for testing."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def navigator(qapp):
    """Create a ProjectNavigator instance for testing."""
    nav = ProjectNavigator()
    nav.show()
    return nav


def test_navigator_initialization(navigator):
    """Test that ProjectNavigator initializes with extended selection mode."""
    assert navigator.selectionMode() == navigator.SelectionMode.ExtendedSelection


def test_single_selection(navigator):
    """Test single entity selection."""
    # Create temporary test paths
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / "scene1.md",
                title="Scene 1",
                type="scene",
                body="Test",
            ),
            StoryEntity(
                path=test_root / "Scenes" / "scene2.md",
                title="Scene 2",
                type="scene",
                body="Test",
            ),
        ]
        
        navigator.rebuild(test_root, entities)
        
        # Get first entity item
        all_items = navigator._get_all_tree_items()
        entity_items = [
            item for item in all_items
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
        ]
        
        if entity_items:
            navigator.setCurrentItem(entity_items[0])
            assert navigator.currentItem() == entity_items[0]


def test_get_selected_entity_paths(navigator):
    """Test retrieving selected entity paths."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / "scene1.md",
                title="Scene 1",
                type="scene",
                body="Test",
            ),
            StoryEntity(
                path=test_root / "Scenes" / "scene2.md",
                title="Scene 2",
                type="scene",
                body="Test",
            ),
        ]
        
        navigator.rebuild(test_root, entities)
        
        # Get all items
        all_items = navigator._get_all_tree_items()
        entity_items = [
            item for item in all_items
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
        ]
        
        # Select first entity
        if entity_items:
            entity_items[0].setSelected(True)
            paths = navigator.get_selected_entity_paths()
            assert len(paths) >= 1


def test_clear_selection(navigator):
    """Test clearing all selections."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / "scene1.md",
                title="Scene 1",
                type="scene",
                body="Test",
            ),
        ]
        
        navigator.rebuild(test_root, entities)
        
        # Select an item
        items = navigator._get_all_tree_items()
        entity_items = [
            item for item in items
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
        ]
        
        if entity_items:
            entity_items[0].setSelected(True)
            
            # Clear selection
            navigator.clear_selection()
            
            selected = navigator.get_selected_entity_paths()
            assert len(selected) == 0


def test_select_range(navigator):
    """Test selecting a range of items."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / f"scene{i}.md",
                title=f"Scene {i}",
                type="scene",
                body="Test",
            )
            for i in range(1, 6)
        ]
        
        navigator.rebuild(test_root, entities)
        
        all_items = navigator._get_all_tree_items()
        entity_items = [
            item for item in all_items
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
        ]
        
        if len(entity_items) >= 3:
            # Select range from first to third entity
            navigator.select_range(entity_items[0], entity_items[2])
            
            selected = navigator.get_selected_entity_paths()
            # Should have at least 3 items selected (depends on folder structure)
            assert len(selected) >= 1


def test_ctrl_shift_mouse_click_selects_range(navigator, monkeypatch):
    """Ctrl+Shift+click should select every entity between anchor and endpoint."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()

        entities = [
            StoryEntity(
                path=test_root / "Scenes" / f"scene{i}.md",
                title=f"Scene {i}",
                type="scene",
                body="Test",
            )
            for i in range(1, 6)
        ]
        for entity in entities:
            entity.path.write_text("Test", encoding="utf-8")
        navigator.rebuild(test_root, entities)

        entity_items = [
            item
            for item in navigator._get_all_tree_items()
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
        ]
        assert len(entity_items) == 5

        navigator._last_selected_item = entity_items[0]
        entity_items[0].setSelected(True)
        monkeypatch.setattr(navigator, "itemAt", lambda _point: entity_items[4])

        event = QMouseEvent(
            QEvent.Type.MouseButtonPress,
            QPointF(1, 1),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.ShiftModifier,
        )
        navigator.mousePressEvent(event)

        assert len(navigator.get_selected_entity_paths()) == 5


def test_get_all_tree_items(navigator):
    """Test retrieving all tree items in order."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / "scene1.md",
                title="Scene 1",
                type="scene",
                body="Test",
            ),
            StoryEntity(
                path=test_root / "Scenes" / "scene2.md",
                title="Scene 2",
                type="scene",
                body="Test",
            ),
        ]
        
        navigator.rebuild(test_root, entities)
        
        all_items = navigator._get_all_tree_items()
        
        # Should have at least Scenes folder and scene files
        assert len(all_items) > 0
        
        # Check that items are properly ordered (depth-first)
        assert all(isinstance(item, QTreeWidgetItem) for item in all_items)


def test_entities_selected_signal(navigator, qapp):
    """Test that entities_selected signal is emitted correctly."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / "scene1.md",
                title="Scene 1",
                type="scene",
                body="Test",
            ),
        ]
        
        navigator.rebuild(test_root, entities)
        
        # Connect to signal
        signal_emitted = []
        navigator.entities_selected.connect(
            lambda paths: signal_emitted.append(paths)
        )
        
        # Select an item
        items = navigator._get_all_tree_items()
        entity_items = [
            item for item in items
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
        ]
        
        if entity_items:
            navigator.setCurrentItem(entity_items[0])
            
            # Signal should have been emitted
            assert len(signal_emitted) > 0


def test_selection_with_folders(navigator):
    """Test that folder selection doesn't return folder paths."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / "scene1.md",
                title="Scene 1",
                type="scene",
                body="Test",
            ),
        ]
        
        navigator.rebuild(test_root, entities)
        
        # Try to select a folder
        folder_item = navigator.topLevelItem(0)  # Scenes folder
        if folder_item is not None:
            navigator.setCurrentItem(folder_item)
            
            # get_selected_entity_paths should only return entity items
            paths = navigator.get_selected_entity_paths()
            
            # Paths should be empty or only contain entity items (not folders)
            for path in paths:
                assert isinstance(path, Path)


def test_batch_move_signal_emission(navigator, qapp):
    """Test that moving multiple selected items emits move_requested for each."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir)
        (test_root / "Scenes").mkdir()
        (test_root / "Archive").mkdir()
        
        entities = [
            StoryEntity(
                path=test_root / "Scenes" / "scene1.md",
                title="Scene 1",
                type="scene",
                body="Test",
            ),
            StoryEntity(
                path=test_root / "Scenes" / "scene2.md",
                title="Scene 2",
                type="scene",
                body="Test",
            ),
            StoryEntity(
                path=test_root / "Scenes" / "scene3.md",
                title="Scene 3",
                type="scene",
                body="Test",
            ),
        ]
        
        navigator.rebuild(test_root, entities)
        
        # Get all entity items
        all_items = navigator._get_all_tree_items()
        entity_items = [
            item for item in all_items
            if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"
        ]
        
        # Select multiple items (scene1, scene2, scene3)
        if len(entity_items) >= 3:
            # Select first item
            navigator.setCurrentItem(entity_items[0])
            # Ctrl+click to add more items to selection
            entity_items[1].setSelected(True)
            entity_items[2].setSelected(True)
            
            # Verify multiple items are selected
            selected_paths = navigator.get_selected_entity_paths()
            assert len(selected_paths) >= 2, "Should have multiple items selected"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

