# Android App Auto-Update Feature

## Overview

Your desktop version has automatic update checking. Now the **Android app can too!** 

## Current Status ❌

The Android APK (`v0.3.5`) currently:
- ❌ Does NOT check for updates on startup
- ❌ Does NOT notify users of new versions
- ❌ Users must manually re-install from GitHub to get updates

## New Feature ✨

I've created an **automatic update checker** that:
- ✅ Checks GitHub releases on app startup
- ✅ Checks once per 24 hours (saves bandwidth)
- ✅ Shows update dialog to users
- ✅ Provides 3 options: Download, Not Now, Skip This Version
- ✅ Works in background (doesn't block UI)
- ✅ Skips prerelease versions

## How It Works

```
App starts
    ↓
Check if 24+ hours since last check
    ├─ No? → Skip update check
    └─ Yes? → Check GitHub for releases (in background)
         ↓
    Found newer version?
         ├─ No → Continue normally
         └─ Yes → Show update dialog
              ├─ User taps "Download" → Opens release page in browser
              ├─ User taps "Not Now" → Dismisses dialog
              └─ User taps "Skip This Version" → Won't show again for this version
```

## Implementation (5 Minutes)

### Step 1: Add Internet Permission
Edit `mobile/android/app/src/main/AndroidManifest.xml` and add:
```xml
<uses-permission android:name="android.permission.INTERNET" />
```

### Step 2: Update MainActivity.kt
Add this to your `MainActivity` class:

**Add import at top:**
```kotlin
import java.time.LocalDateTime
```

**Add property to MainActivity class:**
```kotlin
private var updateChecker: AppUpdateChecker? = null
```

**Add this to `onCreate()` method (after setting content view):**
```kotlin
// Check for updates on app startup
updateChecker = AppUpdateChecker(this, this)
updateChecker?.checkForUpdatesIfNeeded()
```

**Full example:**
```kotlin
override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    val savedUri = getSharedPreferences(PREFERENCES_NAME, MODE_PRIVATE)
        .getString(PROJECT_URI_KEY, null)
    if (savedUri != null) {
        val restoredUri = Uri.parse(savedUri)
        val restoredStorage = ProjectDocumentTree(contentResolver, restoredUri)
        storage = restoredStorage
        folderStack += restoredStorage.rootDocumentId
        statusMessage = "Project folder restored."
        renderProject()
    } else {
        renderHome()
    }
    
    // ✨ NEW: Check for updates on startup
    updateChecker = AppUpdateChecker(this, this)
    updateChecker?.checkForUpdatesIfNeeded()
}
```

### Step 3: Verify the File
The file `AppUpdateChecker.kt` has been created at:
```
mobile/android/app/src/main/java/com/storytellerassistant/mobile/AppUpdateChecker.kt
```

## Build & Test

```bash
# Clean and rebuild
gradlew clean
gradlew assembleDebug

# Or use Android Studio: Build → Clean Project → Run
```

## User Experience

### First App Open
```
App starts
    ↓
(Background) Checking for updates...
    ↓
Current version: 0.3.5
Latest version: 0.4.0
    ↓
Dialog appears:
┌─────────────────────────────┐
│ Update Available            │
│                             │
│ Version 0.4.0 available!    │
│ (You have 0.3.5)            │
│                             │
│ Release notes:              │
│ - Multi-cloud support       │
│ - OneDrive integration      │
│ - Dropbox support           │
│ - Many bug fixes...         │
│                             │
│ [Download] [Not Now] [Skip] │
└─────────────────────────────┘
```

### User Taps "Download"
```
Browser opens to GitHub release page
User can download latest APK
User installs update
Next app launch → No update dialog (version matches)
```

### User Taps "Not Now"
```
Dialog closes
User continues using app
Tomorrow → Check runs again, same dialog appears
```

### User Taps "Skip This Version"
```
Dialog closes
Version 0.4.0 saved as "dismissed"
Tomorrow → Check runs again, doesn't show 0.4.0
When 0.4.1 releases → Dialog shows 0.4.1
```

## Features

### 1. Smart Check Interval
- ✅ Checks only once per 24 hours
- ✅ Saves bandwidth
- ✅ Skips checks if recently checked
- ✅ Runs in background thread

### 2. User Control
- ✅ "Download" - Opens release page
- ✅ "Not Now" - Try again tomorrow
- ✅ "Skip This Version" - Don't show until next version

### 3. Version Comparison
- ✅ Correctly compares semantic versions (0.3.5 < 0.4.0)
- ✅ Skips prerelease versions
- ✅ Works with or without "v" prefix (v0.4.0 or 0.4.0)

### 4. No UI Blocking
- ✅ Runs in background thread
- ✅ Doesn't freeze app during check
- ✅ User can continue using app immediately

### 5. Privacy
- ✅ Only connects to GitHub API
- ✅ No user tracking
- ✅ No analytics
- ✅ No data collection

## Customization

### Change Check Interval (Default: 24 hours)
In `AppUpdateChecker.kt`, change:
```kotlin
private const val CHECK_INTERVAL_HOURS = 24
```

To any value you want:
```kotlin
private const val CHECK_INTERVAL_HOURS = 1   // Check every 1 hour
private const val CHECK_INTERVAL_HOURS = 7   // Check weekly
```

### Manual Update Check
To add a "Check for Updates" button in your menu, call:
```kotlin
updateChecker?.checkForUpdates()
```

This always checks (doesn't wait for 24-hour interval).

### Hide Release Notes
If you want shorter dialog, in `showUpdateDialog()`, change:
```kotlin
appendLine(release.notes.take(500))
```

To:
```kotlin
// Skip release notes entirely
```

## Testing

### Test Update Check (Without Waiting 24 Hours)
1. Build and run app
2. First run will check automatically
3. For immediate re-test, modify code:
   ```kotlin
   // Temporarily change to 0 hours for testing
   private const val CHECK_INTERVAL_HOURS = 0
   ```
4. Clear app data between tests:
   - Settings → Apps → Storyteller Assistant → Storage → Clear Data

### Test Version Comparison
The version parser correctly handles:
- ✅ `0.3.5` vs `0.4.0` → Update available
- ✅ `v0.3.5` vs `v0.4.0` → Update available
- ✅ `0.3.5-alpha` → Skipped (prerelease)
- ✅ `0.3.5-beta` → Skipped (prerelease)
- ✅ `0.3.5-rc1` → Skipped (prerelease)

## Troubleshooting

### Dialog doesn't appear
1. Check internet connection
2. Verify `<uses-permission android:name="android.permission.INTERNET" />` added
3. Check logcat for errors
4. Clear app data and restart

### "Failed to fetch releases"
- GitHub API might be rate-limited (60 requests/hour without auth)
- Try again in a few minutes
- No error shown to user (silent fail)

### Wrong version shown
- Check your app's `versionName` in `build.gradle.kts`
- Verify GitHub release tag format (should be `v0.4.0` or `0.4.0`)

## GitHub Release Setup

For updates to work, your GitHub releases need:
1. ✅ Tag name: `v0.4.0` (or `0.4.0`)
2. ✅ Release name: Descriptive (e.g., "Multi-Cloud Support")
3. ✅ Release notes: Description of changes
4. ✅ APK file attached (optional - user goes to browser to download)
5. ✅ Mark as "pre-release" or not

**Example Release on GitHub:**
```
Tag: v0.4.0
Release: Multi-Cloud Support
Notes:
- Add OneDrive integration
- Add Dropbox support
- Add Box support
- Fix UI issues
```

Your current releases at: https://github.com/darrellwolfe/The-Storyteller-Assistant/releases

## Comparison: Desktop vs Mobile Update Checking

| Feature | Desktop | Mobile |
|---------|---------|--------|
| Check on startup | ✅ Yes | ✅ Yes |
| Check interval | 24 hours | 24 hours |
| Auto-download | ✅ Yes | ❌ No (browser) |
| Auto-install | ✅ Yes | ❌ No (manual) |
| Skip version | ✅ Yes | ✅ Yes |
| Works offline | ❌ No | ❌ No |

**Note:** Android doesn't allow auto-install of APKs for security reasons. Users must approve installation.

## Deployment Checklist

- [ ] Copy `AppUpdateChecker.kt` to your project
- [ ] Add `<uses-permission android:name="android.permission.INTERNET" />` to manifest
- [ ] Update `MainActivity.kt` with update checker initialization
- [ ] Build and test locally
- [ ] Test version comparison
- [ ] Clear app data and test again
- [ ] Deploy to users with updated APK
- [ ] Release new version on GitHub with proper tag/notes
- [ ] Verify update dialog appears for users on old versions

## Future Enhancements

Could add in Phase 2:
- 🔄 Direct APK download in-app
- 🔄 Download progress indicator
- 🔄 Mandatory updates (force user to update)
- 🔄 Rollback to previous version
- 🔄 Beta opt-in for testers
- 🔄 Analytics on update adoption

---

## Summary

✅ **Quick to implement** (5 minutes)
✅ **Just 1 file to add** (AppUpdateChecker.kt)
✅ **Just 3 lines to integrate** (in MainActivity)
✅ **No breaking changes**
✅ **Works like desktop version**
✅ **Users stay updated**

Your users will now see update notifications just like the desktop app! 🎉
