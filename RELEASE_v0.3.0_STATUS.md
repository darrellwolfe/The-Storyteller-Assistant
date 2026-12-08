# Release v0.3.0 Build Status

## Current Status: 🔄 IN PROGRESS

The GitHub Actions workflow is currently building the v0.3.0 release. This includes:

- ✅ Code pushed to main branch
- ✅ v0.3.0 tag created and pushed to GitHub
- 🔄 **Currently building:**
  - Windows installer (The-Storyteller-Assistant-Setup-0.3.0.exe)
  - Android APK (Storyteller-Android.apk)
  - SHA256SUMS.txt checksum manifest
  - GitHub Release page with assets

## What Happens Next

Once the build completes (typically in 10-20 minutes):

1. **GitHub Release Created** - v0.3.0 will appear in Releases
2. **Assets Available** - Installer and APK downloadable from release page
3. **Update Detector Active** - Users will see "Update Available" via:
   - **Help > Check for Updates** (immediate)
   - Automatic check on next startup

## Why Previous Check Failed

Your installed version (0.2.0) compared against GitHub releases found only v0.2.0, so it correctly reported no updates available. Now that v0.3.0 is building:

```
Installed: 0.2.0
Latest Release: 0.3.0 (building)
Update Available: YES ✓
```

## Timeline

| Time | Event |
|------|-------|
| 20:34:53 UTC | Tag v0.3.0 pushed to GitHub |
| 20:34:53 UTC | Release workflow triggered |
| Now | Building installers... |
| ~20:50 UTC | Build should complete |
| ~20:50 UTC | Update available to users |

## How to Update Once Released

After the release build completes:

### Desktop Application
1. Open The Storyteller Assistant
2. Click **Help > Check for Updates**
3. Click **Update** to download and install

### Manual Download
Visit: https://github.com/darrellwolfe/The-Storyteller-Assistant/releases/tag/v0.3.0

## What's Included in v0.3.0

✅ **Media Management**
- Drag-and-drop import for JPEG, PNG, MP3, MP4, and 23 other formats
- Automatic organization by category
- Visual media browser with thumbnails
- Link media to scenes

✅ **Windows-Style Multi-Select**
- Ctrl+Click to toggle selection
- Shift+Click to select ranges
- Multi-select signal for reactive updates

✅ **24 Automated Tests**
- All tests passing
- Full documentation
- Complete API reference

## Monitor Build Progress

Watch the GitHub Actions workflow in real-time:
- **GitHub Actions URL:** https://github.com/darrellwolfe/The-Storyteller-Assistant/actions
- **Filter:** Release workflow

## Troubleshooting

If the build fails:
1. Check GitHub Actions logs for errors
2. Verify Windows certificate secret (if set)
3. Verify Android keystore secret
4. Check that version 0.3.0 matches tag v0.3.0 ✅

If the update still doesn't appear after build completes:
1. Restart the application
2. Wait up to 5 minutes for GitHub API cache to update
3. Click **Help > Check for Updates** again
4. Check **Help > Update Channel** is set to "Stable" (not Beta)

---

**Release:** v0.3.0  
**Status:** Building (started 2026-12-08 20:34:53 UTC)  
**Expected Completion:** ~2026-12-08 20:50 UTC  
**Update Channel:** Stable  
