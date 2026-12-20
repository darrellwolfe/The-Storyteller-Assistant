# Progression Table & Scene Creation Enhancements

## 2026-12-19 Updates

### Progression Table Improvements

#### New Default Column: Character
- **Position:** First column in progression table
- **Type:** Text field (dropdown compatible)
- **Purpose:** Track which character the progression entry applies to
- **Default Columns (in order):**
  1. Character (new)
  2. Power (rank type)
  3. Ability (text)

**Example Progression Row:**
```
Character: Mara
Power:     Fire (rank 2)
Ability:   Fireball
```

#### 10 Blank Rows by Default
- **Availability:** Automatically added when progression table first appears
- **Benefit:** Writers can immediately start filling in progression without adding rows manually
- **Why:** Speeds up data entry - just click and type instead of "Add Row" first
- **Behavior:** Empty rows remain until deleted or populated

**Usage Pattern:**
1. Open Power / Progression tab
2. Select character
3. See 10 blank rows ready to edit
4. Double-click any cell to start entering data
5. Add more rows with "Add Row" button as needed

### Scene Creation Streamlining

#### Quick Scene Creation with Ctrl+N
**New Workflow (Much Faster):**
```
Press Ctrl+N
↓
Choose "Scene" from type list
↓
Press Enter (leave blank) or type custom name
↓
Scene created! Auto-named "Scene 1", "Scene 2", etc.
```

**Old Workflow (Slower):**
```
Press Ctrl+N
↓
Choose "Scene" from type list
↓
Type scene name in dialog
↓
Confirm
↓
Scene created with your name
```

#### How It Works
- **For Scenes:** Empty title field → auto-generates "Scene N" (where N = number of existing scenes + 1)
- **For Other Types:** Still requires you to enter a title (unchanged behavior)
- **Benefit:** Can now create a full outline in seconds

**Example Rapid Outlining Session:**
```
Press Ctrl+N, Enter                    → Scene 1 created
Press Ctrl+N, Enter                    → Scene 2 created
Press Ctrl+N, Enter                    → Scene 3 created
Press Ctrl+N, "The Confrontation"      → Scene 4 created (custom name)
Press Ctrl+N, Enter                    → Scene 5 created
...and so on
```

### Implementation Details

#### progression.py Changes
```python
def default_progression_columns() -> tuple[ProgressionColumn, ...]:
    return (
        ProgressionColumn("character", "Character", "text"),  # NEW
        ProgressionColumn("power", "Power", "rank"),
        ProgressionColumn("ability", "Ability", "text"),
    )
```

**Before:** When no progression entity existed, returned 0 blank rows
**After:** Returns 10 blank rows with all default columns empty but ready to edit

#### main_window.py Changes
```python
def create_entity_dialog(self) -> None:
    # Detects if creating a scene
    is_scene = entity_type.strip().casefold().rstrip("s") == "scene"
    
    # For scenes only: allows empty title → auto-generates
    if is_scene:
        # User can press Enter without typing
        # Auto-generates name if left blank
    else:
        # Still requires explicit title
```

### Use Cases

#### Use Case 1: Character Power Tracking
```
Character: Protagonist
Power:     Fire (Rank 1)
Ability:   Spark

Character: Protagonist  
Power:     Fire (Rank 2)
Ability:   Fireball

Character: Protagonist
Power:     Fire (Rank 3)
Ability:   Inferno
```
Character column makes it easy to track progression across the progression table.

#### Use Case 2: Rapid Scene Outlining
1. Open project
2. Press Ctrl+N → Enter → Scene 1
3. Press Ctrl+N → Enter → Scene 2
4. Press Ctrl+N → Enter → Scene 3
5. ...create 20 scenes in under a minute
6. Then go back and add details to each

#### Use Case 3: Mixed Character Progression
If tracking multiple characters in one progression table:
```
Character: Mara
Power:     Fire (Rank 1)

Character: Kai
Power:     Water (Rank 1)

Character: Mara
Power:     Fire (Rank 2)

Character: Kai
Power:     Water (Rank 2)
```
Character column keeps track of who each row belongs to.

### Tips & Tricks

**Faster Scene Creation:**
- Keep Alt+Tab to focus main window
- Develop muscle memory: Ctrl+N, Enter, Ctrl+N, Enter...
- Use for rapid outlining, fill in details later

**Progression Entry:**
- Use Character dropdown to filter by character
- 10 rows usually enough for initial power curve
- Add more rows as needed with "Add Row" button
- Filter by name to find specific progressions quickly

**Combined Workflow:**
1. Create scene outline with rapid Ctrl+N entries
2. Switch to Power/Progression tab
3. Select character
4. Fill 10 blank rows with power progression
5. Switch back to Editor to write scenes

### Backward Compatibility

✅ **Existing progressions unaffected** - Only new progressions get Character column
✅ **Existing scene creation unchanged** - Non-scene entities still require titles
✅ **No data loss** - Blank rows don't save unless edited

### Technical Notes

- Blank rows are generated in-memory, not persisted
- Saving only writes rows with actual data
- Character column is text but can accept dropdown values
- Scene numbering is dynamic (based on current scene count)
- Works with custom entity types that end in 's' (scenes, scenes, etc.)

