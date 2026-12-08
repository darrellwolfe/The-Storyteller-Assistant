# Quick Start: Testing Media & Multi-Select Features

## Setup

```bash
# Navigate to project
cd C:\Users\darre\OneDrive\_Coding\Coding_Repos\The-Storyteller-Assistant

# Activate virtual environment (if not already active)
.\.venv\Scripts\Activate.ps1

# Run the application
storyteller
```

## Testing Media Management

### 1. Import Media via Drag & Drop

1. Open The Storyteller Assistant
2. Create or open a project
3. Click the **Media** tab
4. Find an image file on your computer (or create a test file)
5. **Drag the image into the media browser**
6. ✅ Image should appear in the grid with thumbnail

### 2. Import via File Browser

1. In the **Media** tab, click **Import Media**
2. Select one or more files (images, audio, video, documents)
3. Click Open
4. ✅ Files should appear in the grid organized by type

### 3. Category Filtering

1. Import several media files of different types
2. Click the category buttons at top (Images, Audio, Video, Documents)
3. ✅ Grid should filter to show only selected category
4. Click **All** to show all media

### 4. Context Menu Operations

1. Right-click on any media thumbnail
2. Click "Open" - should open in system default app
3. Right-click again, click "Delete from Project" - should remove file
4. ✅ File disappears from grid

### 5. Verify Media Storage

1. Open file explorer to your project folder
2. Navigate to `Assets/Image`, `Assets/Audio`, etc.
3. ✅ Media files should be organized in category folders

## Testing Multi-Select Scenes

### 1. Single Selection (Existing Feature)

1. Click on a scene in the project navigator
2. ✅ Scene should be highlighted and loaded in editor

### 2. Toggle Selection with Ctrl+Click

1. Click first scene to select
2. Hold **Ctrl** and click another scene
3. ✅ Both scenes should be highlighted/selected
4. Hold **Ctrl** and click first scene again
5. ✅ First scene should be deselected, second remains selected

### 3. Range Selection with Shift+Click

1. Click first scene in list
2. Hold **Shift** and click a scene further down
3. ✅ All scenes between should be selected (highlighted)

### 4. Visual Feedback

1. Make various selections using Ctrl and Shift
2. ✅ Selected scenes should have distinct visual highlighting
3. Project label shows "No project open" or project name (not affected by selection)

### 5. Programmatic Access

Add this to test multi-select programmatically:

```python
# In Python console or test script
navigator = main_window.project_navigator
selected_paths = navigator.get_selected_entity_paths()
print(f"Selected {len(selected_paths)} entities:")
for path in selected_paths:
    print(f"  - {path.name}")
```

## Running Automated Tests

### Media Manager Tests

```bash
# Run all media manager tests
python -m pytest tests/test_media_manager.py -v

# Run specific test
python -m pytest tests/test_media_manager.py::test_import_media_image -v

# Show test output and prints
python -m pytest tests/test_media_manager.py -v -s
```

**Expected Output:**
```
collected 16 items
test_media_manager.py::test_media_manager_initialization PASSED    [  6%]
test_media_manager.py::test_get_assets_directory PASSED            [ 12%]
test_media_manager.py::test_get_media_subdirectory PASSED          [ 18%]
...
======================== 16 passed in X.XXs ========================
```

### Multi-Select Tests

```bash
# Run all multi-select tests
python -m pytest tests/test_multiselect.py -v

# Run specific test
python -m pytest tests/test_multiselect.py::test_select_range -v
```

**Expected Output:**
```
collected 11 items
test_multiselect.py::test_navigator_initialization PASSED         [  9%]
test_multiselect.py::test_single_selection PASSED                [18%]
test_multiselect.py::test_get_selected_entity_paths PASSED       [27%]
...
======================== 11 passed in X.XXs ========================
```

### All Tests Combined

```bash
# Run both test suites
python -m pytest tests/test_media_manager.py tests/test_multiselect.py -v

# With coverage report
python -m pytest tests/test_media_manager.py tests/test_multiselect.py --cov=storyteller --cov-report=html
```

## Common Test Files

If you don't have test media files, create them:

```python
# Create test image (Python)
import struct
png_header = b'\x89PNG\r\n\x1a\n'
png_data = png_header + b'\x00' * 100
with open('test_image.png', 'wb') as f:
    f.write(png_data)

# Create test audio (minimal MP3 header)
mp3_header = b'ID3' + b'\x00' * 100
with open('test_audio.mp3', 'wb') as f:
    f.write(mp3_header)
```

## Troubleshooting

### Media Tab Not Appearing

**Problem**: Media tab not visible after opening project

**Solution**:
1. Ensure project has `Assets` directory configured
2. Check `storyteller.json` includes `"Assets": "asset"` in directories
3. Close and reopen project

### Multi-Select Not Working

**Problem**: Ctrl+Click doesn't add to selection

**Solution**:
1. Ensure you're clicking on **entity items** (scenes, characters), not folders
2. Single-click first to establish starting point
3. Try Shift+Click to select range

**Problem**: Shift+Click doesn't select range

**Solution**:
1. Click on first scene to select
2. Hold Shift and click on another scene (must be a different scene)
3. All scenes between should select

### Drag & Drop Not Working

**Problem**: Dropping files into media browser doesn't import

**Solution**:
1. Ensure files are being dragged from file explorer (not web browser)
2. Only supported file types are imported (see MEDIA_AND_MULTISELECT.md)
3. Try using Import Media button instead
4. Check that Assets folder is writable

## Performance Testing

### Large Project (100+ Scenes)

```bash
# Create test project with many scenes
python scripts/create_test_project.py --scenes 100 --output test_project/

# Open and test multi-select
storyteller
# File > Open > test_project
# Try selecting range of 50 scenes with Shift+Click
```

**Expected Performance:**
- Range selection completes instantly (<100ms)
- No lag or freeze when selecting
- Display updates smoothly

### Large Media Library (50+ Files)

```bash
# Create test media files
for i in {1..50}; do
    dd if=/dev/zero of="test_image_$i.png" bs=1M count=1
done

# Import all into project Media tab
# Try filtering by category
```

**Expected Performance:**
- Thumbnail rendering completes in <2 seconds
- Filtering instant (<50ms)
- No memory leaks over time

## Integration Verification

### Verify MediaManager Integration

```python
from storyteller.engine.story_engine import StoryEngine
from storyteller.engine.media_manager import MediaManager

# Open project
project = StoryEngine.open_project(Path("your_project"))
engine = StoryEngine(project)

# Access media manager
manager = MediaManager(engine)

# Test basic operations
assets_dir = manager.get_assets_directory()
print(f"Assets directory: {assets_dir}")

media_list = manager.list_project_media()
print(f"Found {len(media_list)} media files")

# Close
engine.close()
```

### Verify Multi-Select Integration

```python
from PySide6.QtWidgets import QApplication
from storyteller.ui.project_navigator import ProjectNavigator

app = QApplication([])
navigator = ProjectNavigator()

# Test multi-select methods
print("Available methods:")
print(f"  - get_selected_entity_paths: {hasattr(navigator, 'get_selected_entity_paths')}")
print(f"  - select_range: {hasattr(navigator, 'select_range')}")
print(f"  - clear_selection: {hasattr(navigator, 'clear_selection')}")

# Test signal
print(f"  - entities_selected signal: {hasattr(navigator, 'entities_selected')}")
```

## Next Steps

After verifying these features work:

1. **User Testing**: Have non-technical users test import workflow
2. **Performance Tuning**: Profile with large projects
3. **Batch Operations**: Implement delete/move for multi-selected scenes
4. **Media Preview**: Show linked media in scene view
5. **Audio Playback**: Add built-in player for audio files

## Reporting Issues

If you find bugs during testing:

1. **Document the Steps**:
   - Exact steps to reproduce
   - What you expected to happen
   - What actually happened

2. **Collect Information**:
   - Windows version
   - Project file count
   - Media file types used
   - Error messages from console

3. **Create Minimal Test Case**:
   - Simplest steps that trigger the bug
   - Smallest media files needed

4. **Report to**:
   - GitHub Issues: https://github.com/darrellwolfe/The-Storyteller-Assistant/issues
   - Use template if available

## Questions or Help?

- Read MEDIA_AND_MULTISELECT.md for comprehensive documentation
- Check IMPLEMENTATION_SUMMARY.md for architecture details
- Review inline code comments for specific implementation details

Enjoy testing! 🎉
