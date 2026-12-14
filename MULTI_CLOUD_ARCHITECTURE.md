# Multi-Cloud Architecture Diagram

## Current Architecture (v0.3.5)

```
MainActivity
    ↓
Intent.ACTION_OPEN_DOCUMENT_TREE
    ↓
Android Storage Access Framework (SAF)
    ├─ Device Storage
    └─ Google Drive (via native integration)
    ↓
ProjectDocumentTree (reads/writes files)
    ↓
Display Project/Markdown
```

## New Architecture (v0.4.0+)

```
MainActivity
    ↓
"Open Project" button click
    ↓
CloudStorageManager.showCloudStorageSelector()
    ↓
Cloud Provider Selection Dialog
    ├─ 📱 Device Storage
    ├─ 🔵 Google Drive
    ├─ 🟦 OneDrive
    ├─ 💧 Dropbox
    └─ 📦 Box
    ↓
Provider-Specific Authentication (if needed)
    ├─ LocalDevice: (no auth)
    ├─ GoogleDrive: (native SAF)
    ├─ OneDrive: → Azure OAuth
    ├─ Dropbox: → Dropbox OAuth
    └─ Box: → Box OAuth
    ↓
Provider-Specific Folder Picker
    ├─ LocalDevice: SAF picker
    ├─ GoogleDrive: SAF picker
    ├─ OneDrive: Microsoft Graph API picker
    ├─ Dropbox: Dropbox API picker
    └─ Box: Box API picker
    ↓
SecureTokenStorage (encryption via Android Keystore)
    ├─ Encrypt OAuth tokens
    ├─ Check expiration
    └─ Auto-refresh if needed
    ↓
ProjectDocumentTree (abstracted for all providers)
    ├─ listChildren()
    ├─ readMarkdown()
    └─ createInboxNote()
    ↓
Display Project/Markdown (same as before)
```

## Class Hierarchy

```
CloudProvider (sealed class)
├── LocalDevice
├── GoogleDrive
├── OneDrive
├── Dropbox
├── Box
└── iCloud (future)

CloudStorageManager (orchestrator)
├── showCloudStorageSelector()
├── handleProviderSelection()
├── logout()
└── getAuthenticatedProviders()

SecureTokenStorage (credential manager)
├── saveToken()
├── getToken()
├── isTokenExpired()
└── clearToken()

ProjectDocumentTree (unchanged, works with all)
├── listChildren()
├── readMarkdown()
└── createInboxNote()

MainActivity (modified)
├── renderHome() - updated
├── openCloudStoragePicker() - NEW
└── handleProviderSelection() - NEW
```

## Data Flow for OneDrive Project Opening

```
1. User taps "Open project folder"
   ↓
2. showCloudStorageSelector() displays dialog
   ↓
3. User selects "OneDrive"
   ↓
4. Check SecureTokenStorage for cached token
   │
   ├─ Token exists & valid?
   │   └─ Use existing token → Jump to step 6
   │
   └─ Token missing/expired?
       ↓
5. Launch OneDrive OAuth flow
   ├─ User logs in to Microsoft account
   ├─ Grants permission to Storyteller Assistant
   ├─ Receives access token
   └─ Store in SecureTokenStorage (encrypted)
   ↓
6. Use Microsoft Graph API to list user's folders
   ├─ GET https://graph.microsoft.com/v1.0/me/drive/root/children
   └─ Display folder picker
   ↓
7. User selects project folder
   ↓
8. Store selected folder reference
   ├─ Provider: "onedrive"
   ├─ Folder ID: "ABC123..."
   └─ Save to SharedPreferences
   ↓
9. Create ProjectDocumentTree instance
   ├─ URI: "onedrive://ABC123/..."
   ├─ Call listChildren()
   └─ Call readMarkdown()
   ↓
10. Display project contents (Markdown files)
    └─ User can browse, read, create notes
```

## Token Lifecycle

```
┌─────────────────────────────────────────────────────┐
│          OneDrive Token Lifecycle                   │
└─────────────────────────────────────────────────────┘

Initial State
    ↓
User selects OneDrive
    ↓
Check SecureTokenStorage.getToken("onedrive")
    ├─ Found? → Check expiration
    │   ├─ Valid? → Use it ✓
    │   └─ Expired? → Refresh or re-auth
    └─ Not found? → Start OAuth
         ↓
    Browser opens to Microsoft login
         ↓
    User authenticates & grants permission
         ↓
    App receives access token + refresh token
         ↓
    SecureTokenStorage.saveToken()
         ├─ Encrypt token using Android Keystore
         ├─ Store IV (initialization vector)
         ├─ Store expiration time
         └─ Save to SharedPreferences
         ↓
    Token Ready ✓
         ↓
    Token used for API calls
         ↓
    1 hour later: Token expires
         ↓
    App checks: isTokenExpired("onedrive")
         ├─ True? → Use refresh token to get new access token
         │   ├─ Make request to OAuth server
         │   ├─ Receive new access token
         │   └─ Update SecureTokenStorage
         └─ False? → Continue using current token
         ↓
    Eventually: User logs out or uninstalls
         ↓
    SecureTokenStorage.clearToken("onedrive")
         └─ Token erased ✓
```

## File Structure After Implementation

```
mobile/android/app/src/main/java/com/storytellerassistant/mobile/
├── MainActivity.kt (modified)
│   ├── Updated renderHome() with cloud selector
│   ├── New openCloudStoragePicker()
│   └── New handleProviderSelection()
│
├── ProjectDocumentTree.kt (unchanged)
│   └── Still works with all provider URIs
│
├── CloudProvider.kt (NEW)
│   ├── enum of cloud services
│   └── Provider metadata
│
├── SecureTokenStorage.kt (NEW)
│   ├── Android Keystore encryption
│   ├── Token save/load
│   └── Expiration management
│
├── CloudStorageManager.kt (NEW)
│   ├── Provider selection UI
│   ├── OAuth orchestration
│   └── Account management
│
├── providers/
│   ├── OneDriveStorage.kt (NEW - Phase 2)
│   │   ├── Microsoft Graph integration
│   │   ├── OAuth with MSAL
│   │   └── Folder browsing
│   │
│   ├── DropboxStorage.kt (NEW - Phase 2)
│   │   ├── Dropbox API integration
│   │   ├── OAuth PKCE flow
│   │   └── File operations
│   │
│   └── BoxStorage.kt (NEW - Phase 2)
│       ├── Box API integration
│       ├── OAuth flow
│       └── Folder browsing
│
└── InboxNoteFormatter.kt (unchanged)

mobile/android/app/src/main/res/
├── raw/
│   └── auth_config_onedrive.json (NEW - Phase 2)
│       └─ Azure OAuth configuration
│
└── values/
    └── strings.xml (updated)
        └─ Add cloud provider labels

mobile/android/
├── build.gradle.kts (updated)
│   └─ Add cloud storage SDK dependencies
│
└── app/
    └── AndroidManifest.xml (updated)
        ├─ Add OneDrive auth redirect handler
        ├─ Add Dropbox auth redirect handler
        └─ Add Box auth redirect handler
```

## Phased Rollout Timeline

```
Week 1 (Current)
├─ CloudProvider.kt ✓
├─ SecureTokenStorage.kt ✓
├─ CloudStorageManager.kt ✓
└─ Documentation ✓

Week 2 (Phase 1)
├─ Update MainActivity to use CloudStorageManager
├─ Update build.gradle with base dependencies
├─ Test cloud provider selector UI
└─ Build APK v0.4.0-beta1

Week 3 (Phase 2 - OneDrive)
├─ Create Azure app registration
├─ Implement OneDriveStorage.kt
├─ Update gradle with MSAL dependency
├─ Test OneDrive authentication & folder picking
└─ Build APK v0.4.0-beta2

Week 4 (Phase 2 - Dropbox)
├─ Create Dropbox app
├─ Implement DropboxStorage.kt
├─ Update gradle with Dropbox SDK
├─ Test Dropbox authentication & folder picking
└─ Build APK v0.4.0-rc1

Week 5 (Phase 2 - Box)
├─ Create Box app
├─ Implement BoxStorage.kt
├─ Update gradle with Box SDK
├─ Test Box authentication & folder picking
└─ Build APK v0.4.0

Week 6 (Testing & Polish)
├─ End-to-end testing with all providers
├─ Performance testing
├─ Security audit
├─ Documentation updates
└─ Build APK v0.4.0 (Release)
```

## User Experience Flow

```
START: User opens Storyteller Assistant v0.4.0
        ↓
    [Home Screen]
    "Your writing stays in ordinary Markdown files"
    
    [Button] "Open project folder"
        ↓
    [Dialog] "Select Cloud Storage"
    ┌─────────────────────────┐
    │ 📱 Device Storage       │
    │ 🔵 Google Drive         │  ← User clicks "Microsoft OneDrive"
    │ 🟦 Microsoft OneDrive   │     (if not already authenticated)
    │ 💧 Dropbox              │
    │ 📦 Box                  │
    └─────────────────────────┘
        ↓
    [Browser Opens]
    User logs into Microsoft account
        ↓
    [Browser]
    "Storyteller Assistant wants access to your files"
    [Grant Access] button
        ↓
    [Browser closes, app returns to foreground]
        ↓
    [OneDrive Folder Picker]
    Lists user's OneDrive folders
    - Documents
    - My Stories  ← User selects
    - Photos
        ↓
    [Project View]
    Shows contents of "My Stories" folder
    - Chapter 1.md
    - Characters.md
    - [Create New Note] button
        ↓
    [User can browse Markdown files]
    - Opens files for reading
    - Creates Inbox notes
    - Later: Edit & sync back to cloud

NEXT SESSION: User opens app
        ↓
    [Home Screen]
    Token still valid in SecureTokenStorage
        ↓
    [Browse Project]  ← "Browse project" button appears
        ↓
    [Project View]
    Instantly shows last opened folder
    No re-authentication needed!
```

## Security Architecture

```
┌─────────────────────────────────────────────────────┐
│          Android Keystore (Hardware-backed)        │
│                                                     │
│  ┌────────────────────────────────────────────┐   │
│  │  tokens_key (256-bit AES)                  │   │
│  │  - Only decryptable by this app            │   │
│  │  - Only decryptable on this device         │   │
│  │  - Hardware-backed (if device supports)    │   │
│  └────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
              ↓ Encrypts tokens using
         ┌─────────────────────────┐
         │  SecureTokenStorage     │
         ├─────────────────────────┤
         │ Encrypted token data:   │
         │ - Base64 ciphertext     │
         │ - IV (randomized)       │
         │ - Expiration timestamp  │
         └─────────────────────────┘
              ↓ Stores in
         ┌─────────────────────────┐
         │  SharedPreferences      │
         │  (app-private)          │
         │                         │
         │ onedrive_token: ...    │
         │ onedrive_iv: ...       │
         │ onedrive_expires: ...  │
         └─────────────────────────┘
```

## Troubleshooting Decision Tree

```
App doesn't show cloud selector?
├─ Check MainActivity updated? YES/NO
├─ Check CloudStorageManager imported? YES/NO
└─ Check build.gradle synchronized? YES/NO

OneDrive picker doesn't appear?
├─ Check Azure credentials correct? YES/NO
├─ Check auth_config_onedrive.json valid? YES/NO
├─ Check MSAL library version? (4.9.3+)
└─ Check internet connection? YES/NO

Token errors?
├─ Check SecureTokenStorage initialized? YES/NO
├─ Check token not expired? YES/NO
├─ Check Android API ≥ 26? YES/NO
└─ Clear SharedPreferences and retry? YES/NO

App crashes on cloud selection?
├─ Check logcat for exact error
├─ Check all required libraries in gradle
├─ Check AndroidManifest.xml OAuth handlers
└─ Run debugger on CloudStorageManager
```
