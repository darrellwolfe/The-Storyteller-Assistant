package com.storytellerassistant.mobile

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.net.Uri
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class CloudStorageManager(
    private val context: Context,
    private val activity: Activity,
    private val tokenStorage: SecureTokenStorage,
) {
    private val scope = CoroutineScope(Dispatchers.Main)
    
    fun showCloudStorageSelector(onSelected: (CloudProvider, Uri?) -> Unit) {
        val providers = CloudProvider.all()
        val displayNames = providers.map { "${it.icon} ${it.name}" }.toTypedArray()
        
        AlertDialog.Builder(activity)
            .setTitle("Select Cloud Storage")
            .setItems(displayNames) { _, index ->
                val selectedProvider = providers[index]
                scope.launch {
                    handleProviderSelection(selectedProvider, onSelected)
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }
    
    private suspend fun handleProviderSelection(
        provider: CloudProvider,
        onSelected: (CloudProvider, Uri?) -> Unit
    ) {
        when (provider) {
            CloudProvider.LocalDevice -> {
                // Trigger the existing local folder picker
                // This should be handled by the caller using openProjectFolderPicker()
                onSelected(provider, null)
            }
            CloudProvider.GoogleDrive -> {
                // For Google Drive, use the existing Storage Access Framework
                // which already supports Google Drive natively
                onSelected(provider, null)
            }
            CloudProvider.OneDrive -> {
                // OneDrive is supported through Storage Access Framework
                // when OneDrive app is installed on Android
                onSelected(provider, null)
            }
            CloudProvider.Dropbox -> {
                // Dropbox is supported through Storage Access Framework
                // when Dropbox app is installed on Android
                onSelected(provider, null)
            }
            CloudProvider.Box -> {
                // Box is supported through Storage Access Framework
                // when Box app is installed on Android
                onSelected(provider, null)
            }
            CloudProvider.iCloud -> {
                // iCloud is not supported on Android
                onSelected(provider, null)
            }
        }
    }
    
    fun logout(provider: CloudProvider) {
        tokenStorage.clearToken(provider)
        // Additional cleanup if needed
    }
    
    fun logoutAll() {
        tokenStorage.clearAllTokens()
    }
    
    fun getAuthenticatedProviders(): List<CloudProvider> {
        return CloudProvider.all().filter { provider ->
            tokenStorage.getToken(provider) != null && !tokenStorage.isTokenExpired(provider)
        }
    }
}
