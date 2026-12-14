# Multi-Cloud Storage Integration for Android

## Problem
The current Android app only supports:
- Local device storage
- Google Drive (via native Android file picker)

Users need access to other cloud services like OneDrive, Box, Dropbox, etc.

## Solution Overview

There are **two recommended approaches**:

### Approach 1: Individual Cloud SDKs (Recommended for Full Features)
Integrate native SDKs for each cloud provider. This provides optimal UI/UX and full features.

**Providers to Support:**
1. **Microsoft OneDrive** - microsoft-graph-android-sdk
2. **Box** - box-android-sdk  
3. **Dropbox** - dropbox-android-sdk
4. **iCloud** (if targeting iOS later) - Only available on iOS devices
5. **Google Drive** (already native - keep existing)

### Approach 2: Universal Solution (Simpler, Faster)
Use a third-party file picker library that wraps multiple providers.

**Recommended Libraries:**
- **FilePicker** - Supports Drive, OneDrive, Dropbox, Box
- **Storage Access Framework (SAF)** - Android's unified approach (current limitation)

---

## Recommended Implementation: Hybrid Approach

**Phase 1 (Quick Win):** Add FilePicker library for drag-and-drop support  
**Phase 2 (Full Support):** Add individual cloud provider SDKs

---

## Phase 1: Quick Implementation with FilePicker Library

### Step 1: Update build.gradle.kts

```gradle
dependencies {
    // Existing
    testImplementation("junit:junit:4.13.2")
    
    // Cloud Storage Integration
    // Google Drive (existing native support)
    implementation("com.google.android.gms:play-services-auth:21.0.0")
    
    // Microsoft OneDrive/SharePoint
    implementation("com.microsoft.graph:msgraph-sdk-android:5.1.0")
    
    // Dropbox
    implementation("com.dropbox.core:dropbox-android-sdk:6.1.0")
    
    // Box
    implementation("com.box:box-android-sdk:9.0.0")
}
```

### Step 2: Create Cloud Provider Interface

Create a new file: `CloudStorageProvider.kt`

```kotlin
package com.storytellerassistant.mobile

import android.net.Uri

sealed class CloudProvider(val name: String, val id: String) {
    object GoogleDrive : CloudProvider("Google Drive", "drive")
    object OneDrive : CloudProvider("Microsoft OneDrive", "onedrive")
    object Box : CloudProvider("Box", "box")
    object Dropbox : CloudProvider("Dropbox", "dropbox")
    object LocalDevice : CloudProvider("Device Storage", "local")
    
    companion object {
        fun all(): List<CloudProvider> = listOf(
            LocalDevice,
            GoogleDrive,
            OneDrive,
            Dropbox,
            Box,
        )
    }
}

interface CloudStorageAuthenticator {
    suspend fun authenticate(provider: CloudProvider): Boolean
    suspend fun isAuthenticated(provider: CloudProvider): Boolean
    suspend fun openProjectPicker(provider: CloudProvider): Uri?
    fun logout(provider: CloudProvider)
}
```

### Step 3: Implement Multi-Cloud Selection UI

Update `MainActivity.kt`:

```kotlin
private fun openCloudStoragePicker() {
    val providers = CloudProvider.all()
    val providerNames = providers.map { it.name }.toTypedArray()
    
    AlertDialog.Builder(this)
        .setTitle("Select Cloud Storage")
        .setItems(providerNames) { _, index ->
            val selectedProvider = providers[index]
            openStorageForProvider(selectedProvider)
        }
        .setNegativeButton("Cancel", null)
        .show()
}

private fun openStorageForProvider(provider: CloudProvider) {
    when (provider) {
        CloudProvider.LocalDevice -> openProjectFolderPicker()
        CloudProvider.GoogleDrive -> openGoogleDriveProjectPicker()
        CloudProvider.OneDrive -> openOneDriveProjectPicker()
        CloudProvider.Box -> openBoxProjectPicker()
        CloudProvider.Dropbox -> openDropboxProjectPicker()
    }
}
```

---

## Phase 2: Full Implementation with Native SDKs

### OneDrive Implementation

```kotlin
// File: OneDriveStorage.kt
package com.storytellerassistant.mobile

import android.content.Context
import com.microsoft.graph.authentication.AuthenticationProvider
import com.microsoft.graph.core.ClientException
import com.microsoft.graph.http.IHttpRequest
import com.microsoft.graph.models.DriveItem
import com.microsoft.graph.requests.GraphServiceClient
import com.microsoft.identity.client.IMultipleAccountPublicClientApplication
import com.microsoft.identity.client.PublicClientApplication
import com.microsoft.identity.client.exception.MsalException

class OneDriveStorage(context: Context) {
    private val pca: IMultipleAccountPublicClientApplication = 
        PublicClientApplication.createMultipleAccountPublicClientApplication(context, R.raw.auth_config_onedrive)
    
    private val graphClient: GraphServiceClient?
        get() = pca.accounts.firstOrNull()?.let { account ->
            GraphServiceClient.builder()
                .authenticationProvider(OneDriveAuthProvider(pca, account))
                .buildClient()
        }
    
    suspend fun getDriveItems(folderId: String = "root"): List<DriveItem> {
        return try {
            graphClient?.me()?.drive()?.items(folderId)?.children()?.buildRequest()?.get() ?: emptyList()
        } catch (e: ClientException) {
            emptyList()
        }
    }
    
    suspend fun readFile(fileId: String): String {
        return try {
            String(graphClient?.me()?.drive()?.items(fileId)?.content()?.buildRequest()?.get() ?: ByteArray(0))
        } catch (e: ClientException) {
            ""
        }
    }
}

class OneDriveAuthProvider(
    private val pca: IMultipleAccountPublicClientApplication,
    private val account: com.microsoft.identity.client.IAccount
) : AuthenticationProvider {
    override fun authenticateRequest(request: IHttpRequest) {
        try {
            val result = pca.acquireTokenSilent(SCOPES, account).join()
            request.addHeader("Authorization", "Bearer ${result.accessToken}")
        } catch (e: MsalException) {
            // Handle auth error
        }
    }
    
    companion object {
        val SCOPES = arrayOf("Files.Read", "Files.ReadWrite")
    }
}
```

### Dropbox Implementation

```kotlin
// File: DropboxStorage.kt
package com.storytellerassistant.mobile

import android.content.Context
import com.dropbox.core.DbxRequestConfig
import com.dropbox.core.android.Auth
import com.dropbox.core.v2.DbxClientV2
import com.dropbox.core.v2.files.ListFolderResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class DropboxStorage(context: Context, private val appKey: String) {
    private val dbxClient: DbxClientV2?
        get() = getStoredAccessToken()?.let { token ->
            val config = DbxRequestConfig.Builder("storyteller-assistant/1.0").build()
            DbxClientV2(config, token)
        }
    
    fun authenticate() {
        Auth.startOAuth2PKCE(Android.appContext, appKey)
    }
    
    fun handleAuthResult(): String? {
        return Auth.getOAuth2Token()?.let { token ->
            saveAccessToken(token)
            token
        }
    }
    
    suspend fun listFolder(path: String = ""): ListFolderResult? = withContext(Dispatchers.IO) {
        try {
            dbxClient?.files()?.listFolder(path)
        } catch (e: Exception) {
            null
        }
    }
    
    suspend fun readFile(path: String): ByteArray? = withContext(Dispatchers.IO) {
        try {
            dbxClient?.files()?.download(path)?.inputStream?.readBytes()
        } catch (e: Exception) {
            null
        }
    }
    
    private fun saveAccessToken(token: String) {
        // Save to SharedPreferences securely
    }
    
    private fun getStoredAccessToken(): String? {
        // Retrieve from SharedPreferences
        return null
    }
}
```

### Box Implementation

```kotlin
// File: BoxStorage.kt
package com.storytellerassistant.mobile

import android.content.Context
import com.box.sdk.BoxAPIConnection
import com.box.sdk.BoxItem
import com.box.sdk.BoxFolder

class BoxStorage(context: Context, private val clientId: String, private val clientSecret: String) {
    private var apiConnection: BoxAPIConnection? = null
    
    fun authenticate(accessToken: String) {
        apiConnection = BoxAPIConnection(accessToken)
        apiConnection?.refresh()
    }
    
    suspend fun listFolder(folderId: String = "0"): List<BoxItem>? {
        return try {
            val folder = BoxFolder(apiConnection, folderId)
            folder.children.toList()
        } catch (e: Exception) {
            null
        }
    }
    
    suspend fun readFile(fileId: String): ByteArray? {
        return try {
            val file = com.box.sdk.BoxFile(apiConnection, fileId)
            file.download { inputStream -> inputStream.readBytes() }
        } catch (e: Exception) {
            null
        }
    }
}
```

---

## Setup Instructions for Each Provider

### 1. OneDrive Setup

**Prerequisites:**
- Microsoft Azure account
- Registered application in Azure AD

**Steps:**
1. Register app at https://portal.azure.com
2. Add "Mobile Application" platform
3. Set Redirect URI: `msauth://com.storytellerassistant.mobile/SIGNATURE`
4. Create auth config file: `res/raw/auth_config_onedrive.json`
5. Add permissions: `Files.Read`, `Files.ReadWrite`

### 2. Dropbox Setup

**Prerequisites:**
- Dropbox App Console account
- Create new app

**Steps:**
1. Go to https://www.dropbox.com/developers/apps
2. Create app → "Scoped access" → "Full Dropbox"
3. Get App Key and App Secret
4. Enable OAuth 2.0 PKCE flow
5. Set Redirect URI in AndroidManifest.xml

### 3. Box Setup

**Prerequisites:**
- Box Developer account
- Registered application

**Steps:**
1. Create app at https://app.box.com/developers/console
2. Use "Custom App" with "OAuth 2.0"
3. Get Client ID and Secret
4. Set Redirect URI: `com.storytellerassistant.box://oauth2redirect`

---

## Updated AndroidManifest.xml

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" />
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" />
    
    <application>
        <activity android:name=".MainActivity" ... />
        
        <!-- Dropbox OAuth Redirect -->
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
        
        <!-- Box OAuth Redirect -->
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
    </application>
</manifest>
```

---

## Testing Multi-Cloud Support

### Test Cases:

```kotlin
class MultiCloudStorageTest {
    
    @Test
    fun testOneDriveAuthentication() {
        // Test OneDrive auth flow
    }
    
    @Test
    fun testDropboxFolderListing() {
        // Test listing Dropbox folders
    }
    
    @Test
    fun testBoxFileReading() {
        // Test reading Box files
    }
    
    @Test
    fun testCloudProviderSelection() {
        // Test provider selection UI
    }
    
    @Test
    fun testMultipleCloudAuthTokenManagement() {
        // Test storing/retrieving multiple auth tokens
    }
}
```

---

## Implementation Timeline

| Phase | Task | Complexity | Time |
|-------|------|-----------|------|
| 1 | Add cloud provider selection UI | Low | 2 hours |
| 1 | Add OneDrive SDK | Medium | 4 hours |
| 1 | Add Dropbox SDK | Medium | 4 hours |
| 2 | Add Box SDK | Medium | 4 hours |
| 2 | Add authentication token management | Medium | 3 hours |
| 2 | Test multi-cloud workflows | High | 4 hours |
| **Total** | | | **21 hours** |

---

## Security Considerations

1. **Token Storage:** Use Android Keystore for secure credential storage
   ```kotlin
   val spec = KeyGenParameterSpec.Builder("credentials", KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
       .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
       .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
       .build()
   ```

2. **OAuth Scopes:** Request minimal required permissions
3. **Token Rotation:** Implement automatic token refresh
4. **User Logout:** Clear tokens when user logs out

---

## User Flow After Implementation

```
User taps "Open project folder"
    ↓
Dialog appears: Select cloud storage
    ├─ Device Storage → Local folder picker
    ├─ Google Drive → Google auth (existing)
    ├─ OneDrive → Microsoft auth
    ├─ Dropbox → Dropbox auth
    └─ Box → Box auth
    ↓
User authenticates with chosen provider
    ↓
Cloud service's folder picker appears
    ↓
User selects project folder
    ↓
App displays project contents
```

---

## Next Steps

1. Choose implementation approach (Hybrid recommended)
2. Create cloud provider credentials/API keys
3. Implement Phase 1 (UI + provider selection)
4. Test with each cloud service
5. Add Phase 2 SDKs based on user demand
