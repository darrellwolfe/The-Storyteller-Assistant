# Multi-Cloud Implementation Checklist

## Phase 1: Framework Setup (Estimated: 1 hour)

### Step 1: Verify Project Structure
- [ ] Navigate to `mobile/android/app/src/main/java/com/storytellerassistant/mobile/`
- [ ] Verify existing files:
  - [ ] `MainActivity.kt` exists
  - [ ] `ProjectDocumentTree.kt` exists
  - [ ] `InboxNoteFormatter.kt` exists

### Step 2: Add New Source Files
- [ ] Copy `CloudProvider.kt` to your project
  ```
  mobile/android/app/src/main/java/com/storytellerassistant/mobile/CloudProvider.kt
  ```
- [ ] Copy `SecureTokenStorage.kt` to your project
  ```
  mobile/android/app/src/main/java/com/storytellerassistant/mobile/SecureTokenStorage.kt
  ```
- [ ] Copy `CloudStorageManager.kt` to your project
  ```
  mobile/android/app/src/main/java/com/storytellerassistant/mobile/CloudStorageManager.kt
  ```

### Step 3: Update Dependencies
- [ ] Open `mobile/android/app/build.gradle.kts`
- [ ] Add this to the `dependencies` block:
  ```gradle
  // Coroutines for async operations
  implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")
  implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.7.3")
  
  // Security - Keystore access
  implementation("androidx.security:security-crypto:1.1.0-alpha06")
  ```
- [ ] Sync gradle

### Step 4: Update MainActivity.kt
- [ ] Add this import at the top:
  ```kotlin
  import android.app.AlertDialog
  import kotlinx.coroutines.CoroutineScope
  import kotlinx.coroutines.Dispatchers
  import kotlinx.coroutines.launch
  ```

- [ ] Add this property to the MainActivity class:
  ```kotlin
  private var cloudStorageManager: CloudStorageManager? = null
  ```

- [ ] Update the `renderHome()` method:
  ```kotlin
  private fun renderHome() {
      val root = createPage("The Storyteller Assistant")
      addText(root, "Your writing stays in ordinary Markdown files.")
      addStatus(root)

      root.addView(makeButton("Open project folder") { openCloudStoragePicker() })
      if (storage != null) {
          root.addView(makeButton("Browse project") { renderProject() })
      }
      setContentView(root)
  }
  ```

- [ ] Add this new method to MainActivity:
  ```kotlin
  private fun openCloudStoragePicker() {
      val tokenStorage = SecureTokenStorage(this)
      cloudStorageManager = CloudStorageManager(this, this, tokenStorage)
      
      cloudStorageManager?.showCloudStorageSelector { provider, uri ->
          when (provider) {
              CloudProvider.LocalDevice, CloudProvider.GoogleDrive -> {
                  // Use existing local/Google Drive picker
                  openProjectFolderPicker()
              }
              else -> {
                  if (uri != null) {
                      // Handle cloud provider selection
                      handleCloudStorageSelection(provider, uri)
                  } else {
                      showMessage("Please select a folder from ${provider.name}")
                  }
              }
          }
      }
  }
  
  private fun handleCloudStorageSelection(provider: CloudProvider, uri: Uri) {
      val selectedStorage = ProjectDocumentTree(contentResolver, uri)
      storage = selectedStorage
      folderStack.clear()
      folderStack += selectedStorage.rootDocumentId
      getSharedPreferences(PREFERENCES_NAME, MODE_PRIVATE)
          .edit()
          .putString(PROJECT_URI_KEY, uri.toString())
          .putString(PROJECT_PROVIDER_KEY, provider.id)
          .apply()
      statusMessage = "Project folder opened from ${provider.name}. Cloud syncing is handled by its storage provider."
      renderProject()
  }
  ```

- [ ] Add this constant to the companion object:
  ```kotlin
  const val PROJECT_PROVIDER_KEY = "project-provider"
  ```

### Step 5: Verify Build
- [ ] Open terminal and navigate to project root
- [ ] Run: `gradlew build` (Windows) or `./gradlew build` (Mac/Linux)
- [ ] Verify no compilation errors
- [ ] Check output for warnings about unused imports

### Step 6: Test Basic Functionality
- [ ] Run app on Android device or emulator
- [ ] Tap "Open project folder"
- [ ] Verify "Select Cloud Storage" dialog appears
- [ ] Verify all 5 providers listed:
  - [ ] 📱 Device Storage
  - [ ] 🔵 Google Drive
  - [ ] 🟦 Microsoft OneDrive
  - [ ] 💧 Dropbox
  - [ ] 📦 Box
- [ ] Select "Device Storage"
- [ ] Verify existing local file picker appears
- [ ] Select a local folder and verify project opens

---

## Phase 2a: OneDrive Integration (Estimated: 4 hours)

### Step 1: Create Azure App Registration
- [ ] Go to https://portal.azure.com
- [ ] Sign in with your Microsoft account
- [ ] Navigate to "Azure Active Directory"
- [ ] Click "App registrations" → "New registration"
- [ ] Fill in:
  - [ ] Name: "Storyteller Assistant"
  - [ ] Supported account types: "Accounts in any organizational directory and personal Microsoft accounts"
  - [ ] Leave Redirect URI blank for now
- [ ] Click "Register"
- [ ] Copy and save the following:
  - [ ] Application (client) ID: `_________________`
  - [ ] Directory (tenant) ID: `_________________`

### Step 2: Configure App Redirect URI
- [ ] In Azure app registration, go to "Authentication"
- [ ] Click "Add a platform"
- [ ] Select "Mobile application"
- [ ] Add Redirect URI: `msauth://com.storytellerassistant.mobile/SIGNATURE`
  (Note: Replace SIGNATURE with your app's signature)
- [ ] Click "Configure"

### Step 3: Get Your App Signature
- [ ] Run this command in terminal:
  ```bash
  keytool -list -v -keystore <path-to-android-debug-keystore> -alias androiddebugkey -storepass android -keypass android
  ```
  Windows default keystore: `C:\Users\<YourUsername>\.android\debug.keystore`
- [ ] Copy the "SHA-1" fingerprint
- [ ] Convert SHA-1 to your app signature (use online converter or use the value)

### Step 4: Set API Permissions
- [ ] In Azure app, go to "API permissions"
- [ ] Click "Add a permission"
- [ ] Select "Microsoft Graph"
- [ ] Choose "Delegated permissions"
- [ ] Search and add:
  - [ ] `Files.Read`
  - [ ] `Files.ReadWrite`
  - [ ] `User.Read`
- [ ] Click "Add permissions"
- [ ] Click "Grant admin consent" (if available)

### Step 5: Create Client Secret
- [ ] Go to "Certificates & secrets"
- [ ] Click "New client secret"
- [ ] Set expiration to your preference
- [ ] Copy and save the secret value: `_________________`
- [ ] ⚠️ Note: Save this immediately - it won't be visible again

### Step 6: Create auth_config_onedrive.json
- [ ] Create new file: `mobile/android/app/src/main/res/raw/auth_config_onedrive.json`
- [ ] Add content:
  ```json
  {
    "client_id": "YOUR_CLIENT_ID_HERE",
    "redirect_uri": "msauth://com.storytellerassistant.mobile/SIGNATURE_HERE",
    "authorities": [
      {
        "type": "AAD",
        "audience": {
          "type": "AzureADandPersonalMicrosoftAccount",
          "tenant_id": "common"
        },
        "authority_url": "https://login.microsoftonline.com/common"
      }
    ],
    "account_mode": "SINGLE",
    "broker_redirect_uri_registered": true
  }
  ```
- [ ] Replace `YOUR_CLIENT_ID_HERE` with your actual Client ID
- [ ] Replace `SIGNATURE_HERE` with your app signature

### Step 7: Update build.gradle.kts
- [ ] Open `mobile/android/app/build.gradle.kts`
- [ ] Add to dependencies (uncomment from MULTI_CLOUD_GRADLE_SETUP.md):
  ```gradle
  implementation("com.microsoft.graph:msgraph-sdk-android:5.14.0")
  implementation("com.microsoft.identity.client:msal:4.9.3")
  ```
- [ ] Sync gradle

### Step 8: Create OneDriveStorage.kt
- [ ] Create file: `mobile/android/app/src/main/java/com/storytellerassistant/mobile/providers/OneDriveStorage.kt`
- [ ] (Use template from MULTI_CLOUD_INTEGRATION.md)
- [ ] Update with your Client ID and scopes

### Step 9: Update AndroidManifest.xml
- [ ] Add these permissions (if not already present):
  ```xml
  <uses-permission android:name="android.permission.INTERNET" />
  <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
  ```

### Step 10: Test OneDrive Integration
- [ ] Run app on device
- [ ] Tap "Open project folder"
- [ ] Select "Microsoft OneDrive"
- [ ] Browser should open to Microsoft login
- [ ] Log in with your Microsoft account
- [ ] Grant permissions when prompted
- [ ] Should return to app and show folder picker
- [ ] Select a folder from OneDrive
- [ ] Verify project opens from OneDrive

### Step 11: Test Token Storage
- [ ] Close and reopen app
- [ ] Verify no re-authentication needed
- [ ] Token should be stored securely

---

## Phase 2b: Dropbox Integration (Estimated: 4 hours)

### Step 1: Create Dropbox App
- [ ] Go to https://www.dropbox.com/developers/apps
- [ ] Click "Create app"
- [ ] Choose:
  - [ ] API: "Scoped access"
  - [ ] Type: "Full Dropbox"
- [ ] App name: "Storyteller Assistant"
- [ ] Click "Create app"
- [ ] Copy and save:
  - [ ] App key: `_________________`
  - [ ] App secret: `_________________`

### Step 2: Configure OAuth
- [ ] In Dropbox App Console
- [ ] Go to "Settings"
- [ ] Enable "OAuth 2.0 PKCE"
- [ ] Add Redirect URIs:
  - [ ] `com.storytellerassistant.mobile://oauth`
  - [ ] `com.storytellerassistant.mobile://oauth2callback`

### Step 3: Set Permissions
- [ ] Go to "Permissions"
- [ ] Enable:
  - [ ] `files.metadata.read`
  - [ ] `files.content.read`
  - [ ] `files.content.write`

### Step 4: Update build.gradle.kts
- [ ] Add to dependencies:
  ```gradle
  implementation("com.dropbox.core:dropbox-android-sdk:6.1.0")
  ```
- [ ] Sync gradle

### Step 5: Create DropboxStorage.kt
- [ ] Create file: `mobile/android/app/src/main/java/com/storytellerassistant/mobile/providers/DropboxStorage.kt`
- [ ] Use template from MULTI_CLOUD_INTEGRATION.md
- [ ] Update with your App Key

### Step 6: Update AndroidManifest.xml
- [ ] Add OAuth callback handler:
  ```xml
  <activity
      android:name="com.dropbox.core.android.AuthActivity"
      android:configChanges="orientation|keyboard"
      android:launchMode="singleTask">
      <intent-filter>
          <action android:name="android.intent.action.VIEW" />
          <category android:name="android.intent.category.BROWSABLE" />
          <category android:name="android.intent.category.DEFAULT" />
          <data android:scheme="db-APP_KEY" />
      </intent-filter>
  </activity>
  ```
- [ ] Replace `APP_KEY` with your actual Dropbox App Key

### Step 7: Test Dropbox Integration
- [ ] Run app on device
- [ ] Tap "Open project folder"
- [ ] Select "Dropbox"
- [ ] Browser should open to Dropbox login
- [ ] Log in with your Dropbox account
- [ ] Grant permissions when prompted
- [ ] Should return to app and show folder picker

---

## Phase 2c: Box Integration (Estimated: 4 hours)

### Step 1: Create Box App
- [ ] Go to https://app.box.com/developers/console
- [ ] Click "Create New App"
- [ ] Choose:
  - [ ] Application type: "Custom App"
  - [ ] Authentication: "OAuth 2.0 with User Authentication"
- [ ] App name: "Storyteller Assistant"
- [ ] Copy and save:
  - [ ] Client ID: `_________________`
  - [ ] Client Secret: `_________________`

### Step 2: Configure OAuth
- [ ] Go to "Configuration"
- [ ] Add Redirect URI: `com.storytellerassistant.box://oauth2redirect`
- [ ] Set "Scopes" to include:
  - [ ] `read:files`
  - [ ] `write:files`

### Step 3: Update build.gradle.kts
- [ ] Add to dependencies:
  ```gradle
  implementation("com.box:box-android-sdk:9.0.0")
  ```
- [ ] Sync gradle

### Step 4: Create BoxStorage.kt
- [ ] Create file: `mobile/android/app/src/main/java/com/storytellerassistant/mobile/providers/BoxStorage.kt`
- [ ] Use template from MULTI_CLOUD_INTEGRATION.md
- [ ] Update with your Client ID/Secret

### Step 5: Update AndroidManifest.xml
- [ ] Add OAuth callback handler:
  ```xml
  <activity
      android:name="com.box.androidsdk.content.BoxAuthentication$BoxAuthenticationActivity"
      android:configChanges="orientation|keyboard"
      android:launchMode="singleTask">
      <intent-filter>
          <action android:name="android.intent.action.VIEW" />
          <category android:name="android.intent.category.BROWSABLE" />
          <category android:name="android.intent.category.DEFAULT" />
          <data android:scheme="box" android:host="boxauth" />
      </intent-filter>
  </activity>
  ```

### Step 6: Test Box Integration
- [ ] Run app on device
- [ ] Tap "Open project folder"
- [ ] Select "Box"
- [ ] Browser should open to Box login
- [ ] Log in with your Box account
- [ ] Grant permissions when prompted
- [ ] Should return to app and show folder picker

---

## Final Verification

### Full End-to-End Testing
- [ ] Test with Local Device Storage
- [ ] Test with Google Drive
- [ ] Test with OneDrive
- [ ] Test with Dropbox
- [ ] Test with Box

### For Each Provider, Verify:
- [ ] Can open project folder
- [ ] Can browse folders
- [ ] Can see Markdown files
- [ ] Can open and read Markdown files
- [ ] Can create Inbox notes
- [ ] Token is saved securely
- [ ] No re-authentication on restart
- [ ] Can logout
- [ ] Can re-authenticate after logout

### Build & Deploy
- [ ] Clean build: `gradlew clean`
- [ ] Build APK: `gradlew assembleDebug`
- [ ] Sign APK (if releasing)
- [ ] Test on multiple devices
- [ ] Update version number in build.gradle.kts
- [ ] Update RELEASE_NOTES.md
- [ ] Update README.md with multi-cloud feature
- [ ] Deploy to users

---

## Troubleshooting During Implementation

### Build Errors
- [ ] Check gradle sync successful
- [ ] Verify all SDK versions match
- [ ] Check for duplicate dependencies
- [ ] Clear gradle cache: `gradlew --stop`

### Runtime Errors
- [ ] Check logcat for specific error messages
- [ ] Verify manifest permissions added
- [ ] Check provider credentials correct
- [ ] Test with Android API ≥ 26

### Authentication Failures
- [ ] Verify credentials in provider console
- [ ] Check redirect URIs match exactly
- [ ] Verify app signature for OneDrive
- [ ] Test with different user account

### File Access Issues
- [ ] Check permissions in provider settings
- [ ] Verify user account has access to folder
- [ ] Test with different folder
- [ ] Check network connectivity

---

## Post-Implementation

### Documentation
- [ ] Update README.md with cloud storage info
- [ ] Create USER_GUIDE.md for multi-cloud usage
- [ ] Document limitations/supported providers
- [ ] Add troubleshooting section

### Marketing
- [ ] Update app description on Play Store
- [ ] Create release notes for v0.4.0
- [ ] Announce feature to users
- [ ] Add to Roadmap/Feature list

### Monitoring
- [ ] Monitor crash reports for auth issues
- [ ] Track user adoption of each provider
- [ ] Gather feedback for improvements
- [ ] Plan Phase 3 (additional providers)

---

## Success Criteria ✅

After completing all phases, your app should:

- ✅ Show cloud provider selection dialog
- ✅ Support local device storage
- ✅ Support Google Drive
- ✅ Support Microsoft OneDrive
- ✅ Support Dropbox
- ✅ Support Box
- ✅ Store credentials securely
- ✅ Handle authentication flows
- ✅ Allow logout/re-authentication
- ✅ Work offline (local storage only)
- ✅ No breaking changes to existing features
- ✅ All existing tests pass

---

## Timeline

| Phase | Tasks | Estimated Time | Actual Time |
|-------|-------|---|---|
| Phase 1 | Framework setup | 1 hour | _____ |
| Phase 2a | OneDrive | 4 hours | _____ |
| Phase 2b | Dropbox | 4 hours | _____ |
| Phase 2c | Box | 4 hours | _____ |
| Testing | Full QA | 4 hours | _____ |
| **Total** | | **17 hours** | **_____ hours** |

---

## Support

If you get stuck:
1. Check the relevant documentation file
2. Review code comments in `.kt` files
3. Check provider's official documentation
4. Test with provider's sample app first
5. Use Android debugger to step through auth flow

Good luck! 🚀
