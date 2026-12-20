# UI Reorganization Guide - Tab Structure Changes

## Overview
The Storyteller Assistant desktop UI has been reorganized to improve usability and reduce visual clutter. The main changes focus on creating a cleaner tab bar with optional tools consolidated into a "More Tools" dropdown tab.

## New Tab Structure

### Main Editor Tabs (Always Visible)
1. **Editor** - Main manuscript editing area
2. **Character Dashboard** - Quick character overview (compact)
3. **Power / Progression** - Character progression tracking and advancement
4. **More Tools** - Collapsible tab containing all optional views

### More Tools Tab Contents (Nested Tabs)
When you open the "More Tools" tab, you'll see these sub-tabs:
- Relationship Explorer
- Story Coach
- Review Mode
- Voice Capture
- Media
- Story Wiki
- Writer Reference
- Statistics
- Timeline
- Plotline Arcs

## Key Improvements

### 1. Character Progression as Dedicated Tab
**Before:** Power/Progression section was at the bottom of the Character Dashboard, requiring significant scrolling to view the progression table.

**After:** 
- Dedicated "Power / Progression" tab with full-screen editing space
- Dedicated character selector for the progression view
- Same all controls and functionality, now fully visible
- Independent from Character Dashboard so both views can be accessed without scrolling

### 2. Compacted Character Dashboard
The Character Dashboard now displays more efficiently:
- Reduced title font size (16px instead of 18px)
- Maximum height constraints on description, biography, locations, and plotlines sections
- Removes unnecessary whitespace
- Sections are now vertically scrollable within their containers
- Quick access to scene appearances table without excessive scrolling

### 3. Optional Tools Grouped in Dropdown
**Benefits:**
- Cleaner main tab bar with just 3 primary tabs + 1 optional group
- Less tab clutter while keeping all features accessible
- Faster switching between primary workflows (Editor → Character Dashboard → Progression)
- Advanced tools (Story Coach, Review Mode, etc.) are one click away in the "More Tools" tab

## Navigation Tips

### Switching Between Main Workflow
1. Click **Editor** to write/edit scene content
2. Click **Character Dashboard** to view character overview
3. Click **Power / Progression** to edit character progression tables
4. Click **More Tools** when you need advanced features

### Accessing Optional Features
1. Click the **More Tools** tab
2. Click the specific sub-tab you need (Story Coach, Timeline, etc.)
3. Use those features as before
4. Return to main tabs when done

## Progression Tab Details

The **Power / Progression** tab includes:
- Character selector dropdown (independent from Dashboard selector)
- Help text explaining cell editing
- Control buttons: Add Column, Rename Column, Hide Column, Remove Column, Add Row, Save Table
- Filter input for searching progression rows
- Full progression table with editable cells
- Status label showing row count and instructions

### Editing Progression
1. Select a character from the dropdown
2. Double-click any cell to edit
3. Use the control buttons to manage columns and rows:
   - **Add Column** - Create new stat/ability/skill column
   - **Rename Column** - Edit column header
   - **Hide Column** - Temporarily hide a column
   - **Remove Column** - Delete a column
   - **Add Row** - Add a progression snapshot or upgrade
   - **Save Table** - Write changes to Markdown files
4. Use Filter to search across all visible rows

## Character Dashboard Compaction Details

The Character Dashboard now shows:
- **Character** selector (unchanged)
- **Title** - Bold, slightly smaller
- **Description** - Max 60px height
- **Biography** - Max 120px height (double-click scenes from here to open them)
- **Appearances** - Shows count
- **Locations visited** - Max 60px height
- **Plotlines** - Max 60px height
- **Scene appearances table** - Full row count at bottom

The progression table is no longer part of this view—it's now its own tab.

## Keyboard Shortcuts
All existing keyboard shortcuts remain unchanged:
- Ctrl+S - Save
- Ctrl+Shift+P - Create Project
- Ctrl+Shift+N - New Folder
- Ctrl+N - New Item
- etc.

## Accessibility
- All tabs remain accessible via keyboard navigation
- Character selectors (Dashboard and Progression) are independent, so you can compare different characters' data
- The progression tab's filter input supports case-insensitive searching across all visible cells

## Technical Notes for Developers

### New Methods
- `_build_character_progression()` - Creates the dedicated progression tab
- `refresh_character_progression_selector()` - Populates progression character list
- `refresh_character_progression_from_selector()` - Updates progression table when character changes
- `clear_progression_display()` - Clears progression tab state

### Tab Index Changes
- Tab 0: Editor
- Tab 1: Character Dashboard (enabled when characters exist)
- Tab 2: Power / Progression (enabled when characters exist)
- Tab 3: More Tools (always visible, contains nested tabs)

The old tab indices for Character Dashboard (1), Relationship Explorer (2), etc. have been reorganized into the nested "More Tools" tab.

## Reverting Changes

If you need to revert to the previous layout:
1. Remove the character progression tab builder call
2. Merge progression controls back into `_build_character_dashboard()`
3. Remove the `self.optional_tabs` QTabWidget
4. Add individual tabs back to `self.editor_tabs`

See git history for the specific changes if needed.
