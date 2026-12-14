package com.storytellerassistant.mobile

import android.net.Uri

sealed class CloudProvider(val name: String, val id: String, val icon: String = "☁") {
    data object GoogleDrive : CloudProvider("Google Drive", "drive", "🔵")
    data object OneDrive : CloudProvider("Microsoft OneDrive", "onedrive", "🟦")
    data object Box : CloudProvider("Box", "box", "🟫")
    data object Dropbox : CloudProvider("Dropbox", "dropbox", "🔵")
    data object LocalDevice : CloudProvider("Device Storage", "local", "📱")
    data object iCloud : CloudProvider("iCloud Drive", "icloud", "☁") // Future: iOS support

    companion object {
        fun all(): List<CloudProvider> = listOf(
            LocalDevice,
            GoogleDrive,
            OneDrive,
            Dropbox,
            Box,
        )

        fun fromId(id: String): CloudProvider? = all().find { it.id == id }
    }
}

interface CloudStorageAuthenticator {
    suspend fun authenticate(provider: CloudProvider): Boolean
    suspend fun isAuthenticated(provider: CloudProvider): Boolean
    suspend fun openProjectPicker(provider: CloudProvider): Uri?
    fun logout(provider: CloudProvider)
}

data class CloudStorageAccount(
    val provider: CloudProvider,
    val userId: String,
    val displayName: String,
    val accessToken: String? = null,
    val refreshToken: String? = null,
    val expiresAt: Long = 0,
)
