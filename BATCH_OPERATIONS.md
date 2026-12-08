# Batch Operations: Multi-Select and Move

## Overview

The Storyteller Assistant supports batch operations on multiple scenes and files through the multi-select feature. This allows you to select multiple items and move them together to a different folder or reorganize them within the same folder.

## Multi-Select Operations

### Selecting Multiple Items

| Action | Result |
|--------|--------|
| **Click** | Select single item |
| **Ctrl+Click** | Add/remove item from selection (toggle) |
| **Shift+Click** | Select all items between this and last selected |
| **Ctrl+A** | Select all items in navigator |

### Examples

**Select 3 consecutive scenes:**
1. Click Scene 1
2. Hold Shift and click Scene 3
3. Scene 1, Scene 2, and Scene 3 are now selected (highlighted in blue)

**Add scenes to selection:**
1. Click Scene 1 (selected)
2. Hold Ctrl and click Scene 5 (Scene 1 and Scene 5 now selected)
3. Hold Ctrl and click Scene 8 (Scene 1, Scene 5, and Scene 8 now selected)

**Deselect a scene:**
1. With Scene 1 and Scene 5 selected
2. Hold Ctrl and click Scene 1 (Scene 1 is deselected, Scene 5 remains selected)

## Batch Move Operations

Once you have multiple items selected, you can move them all to a different folder by dragging and dropping.

### Move to Folder

1. **Select multiple scenes** using Ctrl+Click or Shift+Click
2. **Drag** any selected item to a folder
3. **Drop** to move all selected items to that folder

**Example:** Move 3 scenes to Archive
```
Scenes folder
  ├── Chapter 1
  │   ├── [selected] Opening Scene
  │   ├── [selected] Dialogue
  │   └── [selected] Climax
  └── ...

Archive folder
  └── [drop here to move all 3 scenes]
```

Result: All 3 selected scenes move to Archive folder

### Move to Project Root

1. **Select multiple scenes** in a subfolder
2. **Drag** any selected item to empty space below folders
3. **Drop** to move all selected items to project root

### Reorder Within Folder

If all selected items are in the same folder, you can reorder them:

1. **Select multiple consecutive scenes** (Shift+Click range)
2. **Drag** to new position within the folder
3. **Drop** between two scenes to insert selected group

**Example:** Move scenes 2, 3, 4 before scene 1
```
Before:
  Scene 1
  Scene 2 (selected)
  Scene 3 (selected)
  Scene 4 (selected)
  Scene 5

After drag/drop before Scene 1:
  Scene 2
  Scene 3
  Scene 4
  Scene 1
  Scene 5
```

## Technical Details

### How It Works

The batch move system works by:

1. **Selection Detection** - Tracks all selected items in the tree
2. **Drag Detection** - Captures the drag start from any selected item
3. **Batch Processing** - Sends individual move commands for each selected item
4. **Order Preservation** - Maintains the selection order when reordering

### Move Signals

The navigator emits signals for each move operation:

```python
# Signal emitted for each selected item being moved
navigator.move_requested.emit(source_path, destination_folder)

# Or for reordering within same folder
navigator.reorder_requested.emit(folder_path, [ordered_paths])
```

### Selection Preservation

After a batch move:
- All moved items remain selected in their new location
- Selection is highlighted in blue
- You can immediately move them again without re-selecting

## Supported Batch Operations

| Operation | Supported | Details |
|-----------|-----------|---------|
| **Move to folder** | ✅ Yes | Multiple items → single folder |
| **Move to project root** | ✅ Yes | Multiple items → root directory |
| **Reorder in folder** | ✅ Yes | Reorder multiple items in same folder |
| **Copy** | ⏳ Planned | Duplicate multiple items |
| **Delete** | ⏳ Planned | Delete all selected with confirmation |
| **Change type** | ⏳ Planned | Reclassify multiple items at once |

## Limitations & Constraints

### Single Folder Limitation
When moving to a folder, all selected items must be in the same parent folder if you want to reorder them. Items from different folders cannot be reordered together (they will move but maintain separate orderings).

### Drag Source Requirement
When dragging multiple items, any selected item can be the drag source - the system automatically detects all selections.

### Non-Reversible Operations
Batch moves are not reversible. Use **Ctrl+Z** (if implemented) or manually reorganize if needed.

## API Reference

### ProjectNavigator Methods

#### get_selected_entity_paths()
Returns list of Path objects for all selected entities.

```python
paths = navigator.get_selected_entity_paths()
# Example output: [Path('project/Scenes/scene1.md'), Path('project/Scenes/scene2.md')]
```

#### select_range(start_item, end_item)
Select all items between two items (inclusive).

```python
navigator.select_range(item1, item5)
# Selects items 1, 2, 3, 4, 5
```

#### clear_selection()
Clear all selections.

```python
navigator.clear_selection()
# No items selected after this
```

#### selectedItems()
Get list of currently selected QTreeWidgetItem objects (Qt method).

```python
items = navigator.selectedItems()
# Returns: [QTreeWidgetItem, QTreeWidgetItem, ...]
```

### Signals

#### entities_selected(list[Path])
Emitted when selection changes. Contains list of selected entity paths.

```python
navigator.entities_selected.connect(lambda paths: print(f"Selected: {paths}"))
```

#### move_requested(str, str)
Emitted for each item being moved.

```python
navigator.move_requested.connect(lambda src, dst: print(f"Move {src} to {dst}"))
```

#### reorder_requested(str, list[str])
Emitted when reordering items within same folder.

```python
navigator.reorder_requested.connect(lambda folder, paths: print(f"Reorder {folder}: {paths}"))
```

## Examples

### Move Multiple Scenes to Archive

```python
# In main_window.py or project handler
navigator = self.navigator

# Select scenes programmatically
all_paths = navigator.get_selected_entity_paths()
archive_path = project.path / "Archive"

# Trigger moves (normally done via drag-drop)
for scene_path in all_paths:
    navigator.move_requested.emit(str(scene_path), str(archive_path))
```

### Listener for Batch Operations

```python
def handle_batch_move(source_path: str, destination_path: str):
    """Handle moving a single item in batch operation."""
    source = Path(source_path)
    destination = Path(destination_path)
    
    # Move file on disk
    new_path = destination / source.name
    source.rename(new_path)
    
    # Update metadata
    entity = load_entity(source)
    entity.path = new_path
    entity.save()

navigator.move_requested.connect(handle_batch_move)
```

### Select All Scenes and Move to Archive

```python
# Select all items
navigator.selectAll()  # Qt method

# Get selection
selected = navigator.get_selected_entity_paths()
print(f"Moving {len(selected)} items to archive")

# User would now drag to Archive folder
```

## Testing

Batch operations are tested in `tests/test_multiselect.py`:

- `test_batch_move_signal_emission` - Verifies batch select and move signals

Run tests:
```bash
pytest tests/test_multiselect.py::test_batch_move_signal_emission -v
```

## Troubleshooting

### "Only one item is moving, not all selected"

This might indicate the item you're dragging isn't part of the selection. Make sure all items you want to move are highlighted in blue before dragging.

**Solution:** Reselect items using Ctrl+Click or Shift+Click before dragging.

### "Moved items are in wrong order"

Order is preserved from the display order in the navigator tree, not selection order.

**Solution:** Reorder in the source folder first, then move as a group.

### "Can't reorder items from different folders"

Reordering only works for items in the same folder. Items from different folders are moved but keep separate orderings.

**Solution:** Move items to same folder first, then reorder them together.

## Performance Notes

- Batch operations of 10-50 items complete instantly
- Large batches (100+ items) may take 1-2 seconds depending on disk speed
- File system operations are queued and processed sequentially
- UI remains responsive during batch operations

## Future Enhancements

Planned batch operations for future releases:

1. **Batch Delete** - Delete multiple items with single confirmation
2. **Batch Copy** - Duplicate multiple items to new location
3. **Batch Type Change** - Reclassify multiple items (scene → note, etc.)
4. **Batch Metadata Update** - Apply metadata changes to multiple items
5. **Batch Tags** - Add tags to multiple items at once
6. **Undo/Redo** - Reverse batch operations

---

**Version:** 0.3.0+  
**Status:** Stable (batch move implemented and tested)  
**Last Updated:** 2026-12-08
