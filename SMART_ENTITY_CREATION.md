# Smart Entity Creation with Ctrl+N

## Overview
The Storyteller Assistant now uses intelligent entity creation that removes the need for entity type dialogs. When you press **Ctrl+N**, the application:

1. Determines your current location in the project navigator
2. Maps that location to an entity type based on folder
3. Creates a new entity of that type with an auto-generated name
4. No user interaction required

## How It Works

### Entity Type Detection
The application uses folder context to determine entity type:

```
Scenes folder       → Creates Scene (Scene 1, Scene 2, etc.)
Characters folder  → Creates Character (Character 1, Character 2, etc.)
Locations folder   → Creates Location (Location 1, Location 2, etc.)
Plotlines folder   → Creates Plotline (Plotline 1, Plotline 2, etc.)
Magic Systems      → Creates Magic System (Magic System 1, etc.)
Progressions       → Creates Progression (Progression 1, etc.)
Research folder    → Creates Research (Research 1, Research 2, etc.)
Notes folder       → Creates Note (Note 1, Note 2, etc.)
Custom subfolder   → Creates Note (Note 1, Note 2, etc.)
```

### Subfolder Handling
If you're in a subfolder (e.g., `Scenes/Act1/`), the system looks at the top-level folder (`Scenes`) to determine the type. This means:
- Creating in `Scenes/Act1/` → Creates Scene
- Creating in `Characters/Allies/` → Creates Character
- Creating anywhere else → Creates Note

### Persistent File Types
**Important:** File types are stored in the entity metadata when created and **never change** when files are moved to different folders. Moving a Scene file from the Scenes folder to Notes folder does not change it to a Note type.

## Workflow

### Quick Scene Creation
```
1. Click Ctrl+N
2. Scene file appears (auto-named "Scene 3")
3. Focus goes to the new scene in the editor
```

### Quick Character Creation
```
1. Navigate to Characters folder in the project tree
2. Click Ctrl+N
3. Character file appears (auto-named "Character 2")
4. Focus goes to the new character in the editor
```

### Rapid Sequential Creation
Press Ctrl+N multiple times to create multiple entities in seconds:
```
Ctrl+N → Scene 5 created
Ctrl+N → Scene 6 created
Ctrl+N → Scene 7 created
```

## Implementation Details

### Key Methods

#### `_infer_entity_type_from_context()`
Determines entity type from current navigator selection:
1. Gets the current item from the project tree
2. Extracts the item's file path from metadata
3. Gets the relative path from project root
4. Extracts the first folder component
5. Maps that folder to an entity type using `project.directories`
6. Returns "note" if no mapping is found

#### `create_entity_dialog()`
Refactored to:
1. Infer entity type from folder context
2. Auto-generate a name based on entity count
3. Create the entity directly (no dialog)
4. Select it in the navigator
5. Display any errors to the user

#### `create_scene_quick()`
Wrapper that delegates to `create_entity_dialog()` for Ctrl+N handling.

### Keyboard Handler
The `keyPressEvent()` method now:
- Intercepts Ctrl+N (Qt.Key.Key_N with ControlModifier)
- Calls `create_scene_quick()`
- Accepts the event (prevents propagation)

## Customization

### Adding Custom Folders
To add a new folder type, modify the project's `directories` mapping in [storyteller/models/project.py](/storyteller/models/project.py):

```python
directories: dict[str, str] = field(
    default_factory=lambda: {
        "Scenes": "scene",
        "MyCustomFolder": "my_entity_type",  # New entry
        # ... other folders
    }
)
```

### Auto-Generated Names
Entity names are generated as: `"{EntityType} {Count}"`
- Scene 1, Scene 2, ...
- Character 1, Character 2, ...
- Location 1, Location 2, ...

To customize, modify the naming logic in `create_entity_dialog()`.

## Consistency Rules

1. **Type is immutable:** Once a file is created with a type, moving it to another folder doesn't change its type.
2. **Folder determines initial type:** A new file created in Characters folder will be a Character.
3. **Subfolder inheritance:** Subfolders inherit their parent folder's entity type.
4. **Orphaned files:** Files in unrecognized folders default to "note" type.

## Related Files

- [storyteller/ui/main_window.py](/storyteller/ui/main_window.py) - `keyPressEvent()`, `create_entity_dialog()`, `_infer_entity_type_from_context()`
- [storyteller/models/project.py](/storyteller/models/project.py) - `directories` mapping
- [storyteller/ui/project_navigator.py](/storyteller/ui/project_navigator.py) - Navigator tree structure
- [Revisions.md](/Revisions.md) - Change history

## Testing

The implementation has been verified to:
- ✓ Compile without syntax errors
- ✓ Import successfully in Python
- ✓ Correctly map folders to entity types
- ✓ Preserve types when files are moved
- ✓ Handle subfolders correctly
- ✓ Default to "note" for unknown folders
