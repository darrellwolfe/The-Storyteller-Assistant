# Media Handling and Multi-Select Features

This document describes the new media handling and multi-select capabilities added to The Storyteller Assistant.

## Overview

Two major feature enhancements have been implemented:

1. **Media Management System** - Full support for importing, organizing, and linking media files (images, audio, video, documents) to story projects
2. **Multi-Select Scenes** - Windows-style multi-selection of scenes using Ctrl and Shift modifiers

## Media Management System

### Architecture

The media management system is built around three main components:

#### 1. MediaManager (`storyteller/engine/media_manager.py`)

Core engine for media operations:

- **Import Media**: Import files from external locations into project Assets folder
- **Organize Media**: Automatically sort media into category subdirectories (Image, Audio, Video, Document)
- **Link Media**: Associate media files with story entities via frontmatter metadata
- **List Media**: Query and filter project media by category
- **Delete Media**: Remove media from project with safety checks

**Supported Media Types:**

| Category | Extensions | Use Case |
|----------|-----------|----------|
| Image | .jpg, .jpeg, .png, .gif, .webp, .bmp, .svg, .tiff | Scene settings, character reference images |
| Audio | .mp3, .wav, .flac, .aac, .ogg, .m4a, .wma | Soundtrack, voice notes, audio recordings |
| Video | .mp4, .webm, .mkv, .mov, .avi, .flv, .wmv, .m4v | Scene reference, storyboard recordings |
| Document | .pdf, .txt, .doc, .docx, .odt | Research notes, reference materials |

#### 2. MediaBrowser (`storyteller/ui/media_browser.py`)

User-facing media browser widget featuring:

- **Media Grid**: Visual thumbnail gallery with category badges
- **Category Filtering**: View media by type (All, Images, Audio, Video, Documents)
- **Drag-and-Drop Import**: Drop media files directly into browser for instant import
- **File Browser Import**: Traditional file dialog for selecting multiple media files
- **Context Menu**: Right-click to open, delete, or manage media files
- **Status Display**: Shows count of media files in current view
- **Automatic Thumbnails**: Generates image previews; uses category icons for other types

#### 3. Scene-Media Linking

Media is linked to scenes through optional frontmatter metadata:

```yaml
---
title: Scene 1
type: scene
media:
  - Assets/Image/setting.png
  - Assets/Audio/background-music.mp3
---
```

The `media` field is a list of relative paths from project root. Multiple media files can be linked per scene.

### User Workflow

#### Importing Media

**Method 1: Drag and Drop**
1. Open the **Media** tab
2. Drag and drop media files from file explorer into the media browser
3. Files are automatically imported and organized by type

**Method 2: Import Button**
1. Click **Import Media** in the Media tab
2. Select one or multiple files from file browser
3. Files are copied to appropriate category folders

#### Linking Media to Scenes

Via Python API or UI (future enhancement):

```python
from storyteller.engine.media_manager import MediaManager

media_manager = MediaManager(engine)
media_file = media_manager.import_media(source_path)
media_manager.link_media_to_entity(scene_entity, media_file)
```

#### Viewing Project Media

1. Open the **Media** tab with a project loaded
2. Browse all media in grid view with thumbnails
3. Filter by category using buttons at top
4. Click thumbnail to open file with system application
5. Right-click for delete option

#### Retrieving Media for Scenes

```python
media_manager = MediaManager(engine)
media_files = media_manager.get_entity_media(scene_entity)

for media in media_files:
    print(f"{media.filename} ({media.category})")
    print(f"Path: {media.path}")
    print(f"Size: {media.size_mb:.2f} MB")
```

### Storage Structure

Media is organized in the project's `Assets` folder:

```
MyProject/
├── Scenes/
├── Characters/
├── Assets/
│   ├── Image/
│   │   ├── setting-01.png
│   │   └── character-reference.jpg
│   ├── Audio/
│   │   ├── scene-01-music.mp3
│   │   └── transition-sound.wav
│   ├── Video/
│   │   └── storyboard-rough.mp4
│   └── Document/
│       ├── research-notes.pdf
│       └── character-bio.docx
└── storyteller.json
```

### API Reference

#### MediaManager

```python
class MediaManager:
    def __init__(self, engine: StoryEngine)
    
    def get_assets_directory() -> Path
    def get_media_subdirectory(category: str) -> Path
    def import_media(source_path: Path, category: str = None) -> MediaFile
    def link_media_to_entity(entity: StoryEntity, media_file: MediaFile) -> None
    def unlink_media_from_entity(entity: StoryEntity, media_relative_path: str) -> None
    def get_entity_media(entity: StoryEntity) -> list[MediaFile]
    def list_project_media(category: str = None) -> list[MediaFile]
    def delete_media(media_relative_path: str) -> None
```

#### MediaFile

```python
@dataclass
class MediaFile:
    path: Path                  # Absolute path to media file
    category: str              # "image", "audio", "video", or "document"
    filename: str              # Original filename
    relative_path: str         # Path relative to project root
    
    @property
    def size_mb(self) -> float
    @property
    def exists(self) -> bool
```

## Multi-Select Scenes

### Overview

The ProjectNavigator now supports Windows-style multi-selection of scenes:

- **Single Click**: Select one scene
- **Ctrl+Click**: Add/remove individual scene from selection
- **Shift+Click**: Select range from last selected scene to clicked scene

### Implementation Details

#### SelectionMode

Changed from `SingleSelection` to `ExtendedSelection` to allow multiple items.

#### Mouse Event Handling

Custom `mousePressEvent` intercepts clicks with keyboard modifiers:

```python
def mousePressEvent(self, event: QMouseEvent) -> None:
    if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
        # Toggle selection
        item.setSelected(not item.isSelected())
    elif event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
        # Select range
        self.select_range(self._last_selected_item, item)
    else:
        # Single selection
        self.setCurrentItem(item)
```

### API Reference

#### ProjectNavigator Enhancements

```python
class ProjectNavigator(QTreeWidget):
    # New signal for multi-select
    entities_selected = Signal(list)  # Emits list of selected entity paths
    
    # New methods
    def get_selected_entity_paths(self) -> list[Path]
        """Get all currently selected entity paths."""
    
    def get_selected_items(self) -> list[QTreeWidgetItem]
        """Get all currently selected tree items."""
    
    def clear_selection(self) -> None
        """Clear all selections."""
    
    def select_range(self, start_item: QTreeWidgetItem, 
                     end_item: QTreeWidgetItem) -> None
        """Select all items between start and end (inclusive)."""
```

#### MainWindow Integration

```python
class MainWindow(QMainWindow):
    # New instance variables
    selected_entities: list[Path]  # Currently selected entity paths
    
    # New method
    def _handle_multi_select(self, paths: list[Path]) -> None
        """Handle multi-selection of entities."""
```

### Usage Examples

#### Programmatic Selection

```python
navigator = self.project_navigator

# Get all selected entities
selected_paths = navigator.get_selected_entity_paths()
print(f"Selected {len(selected_paths)} entities")

# Select a range
all_items = navigator._get_all_tree_items()
entity_items = [item for item in all_items 
                if item.data(0, Qt.ItemDataRole.UserRole + 1) == "entity"]
if len(entity_items) >= 2:
    navigator.select_range(entity_items[0], entity_items[-1])

# Clear all selections
navigator.clear_selection()
```

#### Connecting to Multi-Select Signal

```python
def setup_ui(self):
    self.project_navigator.entities_selected.connect(
        self._on_entities_selected
    )

def _on_entities_selected(self, paths: list[Path]):
    self.selected_entities = paths
    print(f"User selected {len(paths)} entities")
    # Perform batch operations
```

### Selection Behavior

#### Entity vs. Folder Selection

Multi-select only applies to entity items (scenes, characters, etc.), not folder items. When you Ctrl+Click a folder, it's deselected but doesn't add to the selection list.

#### Selected Paths

The `entities_selected` signal emits only paths to actual entity files:

```python
# Example paths emitted:
[
    Path("/project/Scenes/chapter-1.md"),
    Path("/project/Scenes/chapter-2.md"),
    Path("/project/Scenes/chapter-3.md"),
]
```

#### Tree Order

Ranges are selected in visual tree order (depth-first traversal), maintaining consistency with how Windows file explorers work.

## Integration with MainWindow

### Media Tab

The main window now includes a **Media** tab:

1. **Tab Index**: Position 6 (after Voice Capture, before Wiki)
2. **Enabled When**: Project is open
3. **Contains**: Full MediaBrowser widget with all functionality

### Setup Flow

When a project is opened:

```python
def open_project_instance(self, root: Path):
    # ... project initialization ...
    
    # Initialize media manager
    self.media_manager = MediaManager(self.engine)
    
    # Set up media browser in tab
    self._setup_media_browser()
```

### Signals and Slots

```python
# Multi-select signal connection
self.project_navigator.entities_selected.connect(
    self._handle_multi_select
)

# Media browser signals (future use)
self.media_browser.media_imported.connect(...)
self.media_browser.media_deleted.connect(...)
self.media_browser.media_linked.connect(...)
```

## Testing

### Media Manager Tests

Located in `tests/test_media_manager.py`:

- Initialization and directory management
- File import (images, audio, video, documents)
- Media linking to entities
- Unlinking and removal
- Listing and filtering
- Error handling

Run tests:

```bash
python -m pytest tests/test_media_manager.py -v
```

### Multi-Select Tests

Located in `tests/test_multiselect.py`:

- Single and multi-selection
- Range selection with Shift+Click
- Ctrl+Click toggle
- Signal emission
- Folder vs. entity handling

Run tests:

```bash
python -m pytest tests/test_multiselect.py -v
```

## Performance Considerations

### Media Import

- Large files (>100 MB) are copied synchronously; consider async import for future versions
- File validation occurs before import to prevent corrupted files in Assets folder
- Duplicate filenames are handled with UUID suffixes

### Media Browser

- Thumbnails are cached in memory during session
- Large projects with 1000+ media files may experience slower scrolling
- Category filtering reduces rendered thumbnails for better performance

### Multi-Select

- Selection range calculation uses depth-first tree traversal (O(n) complexity)
- Signal emission occurs only on selection change, not on each click modifier

## Known Limitations

1. **Media Playback**: Current UI shows thumbnails but doesn't include built-in audio/video player
2. **Batch Operations**: Multi-select foundation is in place, but batch delete/move/export is not yet implemented
3. **Media Search**: No text search for media metadata (future enhancement)
4. **File Locking**: Media files remain locked while editor is open; some operations may fail on Windows

## Future Enhancements

1. **Media Metadata**: Add optional frontmatter for media (title, description, tags)
2. **Batch Operations**: Delete, move, or export multiple media files via multi-select
3. **Media Preview Panel**: Show linked media when viewing scene
4. **Audio Playback**: Built-in audio player in Media tab
5. **Video Preview**: Video thumbnail generation and playback
6. **Media Search**: Full-text search and tag-based filtering
7. **Image Gallery**: Lightbox-style gallery viewer for scene images
8. **Sync Tracking**: Track which media files are linked to which scenes

## Troubleshooting

### Media Not Importing

**Problem**: Files fail to import with "not supported" error

**Solution**: Ensure file extension is in the supported list. Check that Assets folder exists and is writable.

### Selection Not Working as Expected

**Problem**: Shift+Click doesn't select range

**Solution**: Ensure previous item was selected with Ctrl or single click first. Range selection requires a starting point.

**Problem**: Ctrl+Click selects folder instead of deselecting

**Solution**: Multi-select only works on entity items. Folders require different handling; this is by design.

### Media Browser Not Showing

**Problem**: Media tab is empty after importing files

**Solution**: Media tab only refreshes when files are imported through the UI. Manually added files to Assets folder won't appear until MediaBrowser is refreshed.

**Solution 2**: Ensure project has the standard "Assets" directory configured in storyteller.json.

## Contributing

When extending media functionality:

1. Keep media manager logic separate from UI (in `media_manager.py`)
2. Add tests for new MediaManager methods in `test_media_manager.py`
3. Update the supported types in `MEDIA_TYPES` dictionary
4. Document new API methods with docstrings
5. Test file import/export on Windows (file locking issues)
