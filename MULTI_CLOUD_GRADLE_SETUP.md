# Multi-Cloud Android Dependencies

Add these dependencies to `mobile/android/app/build.gradle.kts`:

## Updated build.gradle.kts

```gradle
plugins {
    id("com.android.application")
}

val releaseKeystorePath = System.getenv("ANDROID_KEYSTORE_PATH")
val releaseKeystorePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
val releaseKeyAlias = System.getenv("ANDROID_KEY_ALIAS")
val releaseKeyPassword = System.getenv("ANDROID_KEY_PASSWORD")
val requestedVersionName = providers.gradleProperty("versionName").orNull
val requestedVersionCode = providers.gradleProperty("versionCode").orNull?.toIntOrNull()

android {
    namespace = "com.storytellerassistant.mobile"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.storytellerassistant.mobile"
        minSdk = 26
        targetSdk = 37
        versionCode = requestedVersionCode ?: 6
        versionName = requestedVersionName ?: "0.3.5"
    }

    if (
        releaseKeystorePath != null &&
        releaseKeystorePassword != null &&
        releaseKeyAlias != null &&
        releaseKeyPassword != null
    ) {
        signingConfigs.create("release") {
            storeFile = file(releaseKeystorePath)
            storePassword = releaseKeystorePassword
            keyAlias = releaseKeyAlias
            keyPassword = releaseKeyPassword
        }
        buildTypes.getByName("release") {
            signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    testOptions {
        unitTests.isReturnDefaultValues = true
    }
}

dependencies {
    // Testing
    testImplementation("junit:junit:4.13.2")
    
    // Core Android
    implementation("androidx.appcompat:appcompat:1.6.1")
    implementation("androidx.constraintlayout:constraintlayout:2.1.4")
    
    // Coroutines for async operations
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.7.3")
    
    // ============ CLOUD STORAGE INTEGRATIONS ============
    
    // Google Drive & Play Services
    implementation("com.google.android.gms:play-services-auth:21.0.0")
    implementation("com.google.android.gms:play-services-drive:17.0.0")
    
    // Microsoft Graph (OneDrive, SharePoint)
    // Phase 2 - Start with this for OneDrive support
    // implementation("com.microsoft.graph:msgraph-sdk-android:5.14.0")
    // implementation("com.microsoft.identity.client:msal:4.9.3")
    
    // Dropbox SDK
    // Phase 2 - Add when ready for Dropbox support
    // implementation("com.dropbox.core:dropbox-android-sdk:6.1.0")
    
    // Box SDK
    // Phase 2 - Add when ready for Box support
    // implementation("com.box:box-android-sdk:9.0.0")
    
    // HTTP Client (useful for OAuth flows)
    implementation("com.squareup.okhttp3:okhttp:4.11.0")
    
    // JSON parsing
    implementation("com.google.code.gson:gson:2.10.1")
    
    // Security - Keystore access
    implementation("androidx.security:security-crypto:1.1.0-alpha06")
}
```

## Detailed Setup Instructions

### 1. For Phase 1 (Current - Local + Google Drive):
No new dependencies needed. The current app already supports:
- Local device storage (via Storage Access Framework)
- Google Drive (via native Android file picker)

### 2. For Phase 2 (Multi-Cloud Support):

#### Microsoft OneDrive Setup:

```gradle
// Add to dependencies
implementation("com.microsoft.graph:msgraph-sdk-android:5.14.0")
implementation("com.microsoft.identity.client:msal:4.9.3")
implementation("com.microsoft.identity.client.extensions:msal-extension-glue:1.0.0")
```

Create `res/raw/auth_config_onedrive.json`:
```json
{
  "client_id": "YOUR_AZURE_CLIENT_ID",
  "redirect_uri": "msauth://com.storytellerassistant.mobile/SIGNATURE_HASH",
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
  "account_mode": "MULTIPLE",
  "broker_redirect_uri_registered": true,
  "http_client": {
    "connect_timeout": 10000,
    "read_timeout": 30000
  }
}
```

#### Dropbox Setup:

```gradle
// Add to dependencies
implementation("com.dropbox.core:dropbox-android-sdk:6.1.0")
```

Add to `AndroidManifest.xml`:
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

#### Box Setup:

```gradle
// Add to dependencies
implementation("com.box:box-android-sdk:9.0.0")
```

### 3. Create Provider Credentials:

**Microsoft Azure (OneDrive):**
1. Go to https://portal.azure.com
2. Azure Active Directory → App registrations → New registration
3. Name: "Storyteller Assistant Mobile"
4. Supported account types: "Accounts in any organizational directory and personal Microsoft accounts"
5. Add Mobile platform → Redirect URI: `msauth://com.storytellerassistant.mobile/SIGNATURE`
6. API Permissions → Add: Files.Read, Files.ReadWrite
7. Create a client secret (Applications → Certificates & secrets)

**Dropbox:**
1. Go to https://www.dropbox.com/developers/apps
2. Create app → Scoped access → Full Dropbox → Select "Create app"
3. App name: "Storyteller Assistant"
4. Copy App Key and App Secret
5. Enable "Proof Key for Public Clients (PKCE)"
6. Add Redirect URI: `com.storytellerassistant.box://oauth2redirect`

**Box:**
1. Go to https://app.box.com/developers/console
2. Create app → Custom App → OAuth 2.0 with User Authentication
3. App name: "Storyteller Assistant"
4. Copy Client ID and Client Secret
5. Add Redirect URI: `com.storytellerassistant.box://oauth2redirect`

## Phased Implementation Strategy

### Phase 1 (Current - Already Working):
- ✅ Local Device Storage
- ✅ Google Drive (native Android picker support)

### Phase 2 (Recommended Next):
- 📋 UI: Cloud provider selector
- 📋 UI: Provider authentication status
- 📋 OneDrive integration (most requested)
- 📋 Dropbox integration
- 📋 Test with real accounts

### Phase 3 (Optional Future):
- 📋 Box integration
- 📋 Amazon S3 integration
- 📋 FTP/SFTP support
- 📋 Self-hosted WebDAV

## Migration Path

1. **Week 1:** Add provider selection UI
2. **Week 2:** Implement OneDrive SDK
3. **Week 3:** Implement Dropbox SDK  
4. **Week 4:** Testing & refinement
5. **Week 5:** Release v0.4.0 with multi-cloud support

## Verification Checklist

- [ ] Project builds with updated dependencies
- [ ] App still works with local device storage
- [ ] App still works with Google Drive
- [ ] Cloud provider selector UI appears
- [ ] OneDrive authentication works
- [ ] OneDrive folder picker works
- [ ] Dropbox authentication works
- [ ] Dropbox folder picker works
- [ ] Can open projects from each cloud provider
- [ ] Can read Markdown files from each provider
- [ ] Can create Inbox notes across providers
