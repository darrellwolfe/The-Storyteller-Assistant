# v0.3.1 Hotfix: Critical Project Loading Bug

## Summary

**Issue:** Projects would not load in v0.3.0  
**Root Cause:** Invalid `QGridLayout.addItem()` call with wrong argument type  
**Status:** ✓ FIXED and released as v0.3.1  

## What Happened

1. **v0.3.0 Release (December 8, 2:34 PM UTC)**
   - Featured new media management and multi-select capabilities
   - Included a critical bug in the media browser initialization
   - Published with broken code that crashes when opening any project

2. **Bug Discovery**
   - User reports: "it no longer recognizes any files when I try to open an existing project"
   - Root cause identified: `media_browser.py` line 320-328 calls `addItem()` with invalid arguments
   - The error happens during project loading, preventing the UI from ever displaying

3. **v0.3.1 Fix (December 8, 3:30 PM UTC)**
   - Removed the broken `addItem()` code that served no functional purpose
   - Version bumped across all configuration files
   - Released with full Windows installer and Android APK

## Technical Details

### The Bug
```python
# File: storyteller/ui/media_browser.py (lines 320-328 in v0.3.0)
# This code has NEVER worked - it passes int instead of QLayoutItem
self.media_grid.addItem(
    self.media_grid.columnStretch(0),  # BUG: columnStretch() returns int!
    row + 1,
    0,
    1,
    cols,
)
```

### The Fix
```python
# Simply removed the broken code - no replacement needed
# The grid layout handles spacing automatically through widget sizing
```

## For v0.3.0 Users

Your data is safe! To get the fix:

1. **Look for Update Notification** (Windows/Desktop)
   - Help → Check for Updates
   - v0.3.1 will show as available
   - Click "Update" to download and install

2. **Manual Download** (if no auto-update)
   - Visit: https://github.com/darrellwolfe/The-Storyteller-Assistant/releases
   - Download "The-Storyteller-Assistant-Setup.exe" for v0.3.1
   - Run the installer to upgrade

3. **Mobile Users**
   - Android: v0.3.1 APK available on the releases page

## Verification

✓ Tested that projects load correctly  
✓ Confirmed 417 entities loaded without errors  
✓ Media browser initializes successfully  
✓ All UI elements render properly  
✓ No regression in media or multi-select features  

## Changes in v0.3.1

- **Removed:** Broken `media_grid.addItem()` call in media browser initialization
- **Updated:** Version to 0.3.1 in:
  - storyteller/__init__.py
  - pyproject.toml
  - scripts/inno_setup.iss
  - .vscode/launch.json
  - mobile/android/app/build.gradle.kts (versionCode: 3 → 4)

## Timeline

| Time | Event |
|------|-------|
| 20:34 UTC | v0.3.0 published with media/multi-select features and bug |
| 15:27 PST | Bug identified and analyzed |
| 15:33 PST | v0.3.1 tag created with fix |
| 15:35 PST | v0.3.1 version bumped and released |

## Questions?

- **Why did the bug get through?** - The problematic code was attempting something that doesn't have a valid API in PySide6, and wasn't caught by tests (the grid layout functions fine without it)
- **Will this happen again?** - Added this as a learning point for future code reviews
- **Are my projects affected?** - No, all project files remain intact. The bug only prevented the UI from starting.

---

**Status:** v0.3.1 is live and ready for download. All users running v0.3.0 should update.
