package com.storytellerassistant.mobile

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.SharedPreferences
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Handler
import android.os.Looper
import android.widget.Toast
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import kotlin.concurrent.thread

data class ReleaseInfo(
    val version: String,
    val name: String,
    val notes: String,
    val downloadUrl: String,
    val isPrerelease: Boolean,
)

class AppUpdateChecker(
    private val context: Context,
    private val activity: Activity,
) {
    private val preferences: SharedPreferences = 
        context.getSharedPreferences("app_updates", Context.MODE_PRIVATE)
    
    private val mainHandler = Handler(Looper.getMainLooper())
    
    companion object {
        private const val GITHUB_API_URL = "https://api.github.com/repos/darrellwolfe/The-Storyteller-Assistant/releases"
        private const val REPOSITORY = "darrellwolfe/The-Storyteller-Assistant"
        private const val LAST_CHECK_KEY = "last_update_check"
        private const val DISMISSED_VERSION_KEY = "dismissed_update_version"
        private const val CHECK_INTERVAL_HOURS = 24
    }
    
    fun checkForUpdatesIfNeeded() {
        val lastCheck = preferences.getLong(LAST_CHECK_KEY, 0)
        val now = System.currentTimeMillis()
        val hoursSinceLastCheck = (now - lastCheck) / (1000 * 60 * 60)
        
        if (hoursSinceLastCheck >= CHECK_INTERVAL_HOURS) {
            checkForUpdates()
        }
    }
    
    fun checkForUpdates() {
        // Run in background thread to avoid blocking UI
        thread {
            try {
                val latestRelease = fetchLatestRelease()
                if (latestRelease != null) {
                    preferences.edit()
                        .putLong(LAST_CHECK_KEY, System.currentTimeMillis())
                        .apply()
                    
                    val currentVersion = getCurrentAppVersion()
                    if (shouldShowUpdateDialog(latestRelease.version, currentVersion)) {
                        mainHandler.post {
                            showUpdateDialog(latestRelease)
                        }
                    }
                }
            } catch (e: Exception) {
                // Silently fail - don't interrupt user experience
            }
        }
    }
    
    private fun fetchLatestRelease(): ReleaseInfo? {
        return try {
            val url = URL(GITHUB_API_URL)
            val connection = url.openConnection() as HttpURLConnection
            connection.requestMethod = "GET"
            connection.setRequestProperty("Accept", "application/vnd.github.v3+json")
            connection.connectTimeout = 5000
            connection.readTimeout = 5000
            
            if (connection.responseCode == 200) {
                val reader = BufferedReader(InputStreamReader(connection.inputStream))
                val response = reader.readText()
                reader.close()
                
                parseGitHubResponse(response)
            } else {
                null
            }
        } catch (e: Exception) {
            null
        }
    }
    
    private fun parseGitHubResponse(json: String): ReleaseInfo? {
        return try {
            // Simple JSON parsing (for production, consider using a JSON library)
            val releases = json.split("},{")
            if (releases.isEmpty()) return null
            
            var latestRelease: ReleaseInfo? = null
            
            for (releaseStr in releases) {
                try {
                    val tagNameMatch = """"tag_name":"([^"]+)""".toRegex().find(releaseStr)
                    val nameMatch = """"name":"([^"]+)""".toRegex().find(releaseStr)
                    val bodyMatch = """"body":"([^"]+(?:\\n[^"]+)*)""".toRegex().find(releaseStr)
                    val prerelease = releaseStr.contains(""""prerelease":true""")
                    
                    // Skip prerelease versions
                    if (prerelease) continue
                    
                    if (tagNameMatch != null && nameMatch != null) {
                        val version = tagNameMatch.groupValues[1]
                        val name = nameMatch.groupValues[1]
                        val notes = bodyMatch?.groupValues?.get(1) ?: "No release notes"
                        
                        // Construct download URL
                        val downloadUrl = "https://github.com/$REPOSITORY/releases/tag/$version"
                        
                        latestRelease = ReleaseInfo(
                            version = version,
                            name = name,
                            notes = notes,
                            downloadUrl = downloadUrl,
                            isPrerelease = false,
                        )
                        break // Get first non-prerelease
                    }
                } catch (e: Exception) {
                    continue
                }
            }
            
            latestRelease
        } catch (e: Exception) {
            null
        }
    }
    
    private fun shouldShowUpdateDialog(latestVersion: String, currentVersion: String): Boolean {
        val dismissed = preferences.getString(DISMISSED_VERSION_KEY, "")
        if (dismissed == latestVersion) {
            return false // User dismissed this version
        }
        
        return compareVersions(latestVersion, currentVersion) > 0
    }
    
    private fun compareVersions(v1: String, v2: String): Int {
        val parts1 = extractVersionNumbers(v1)
        val parts2 = extractVersionNumbers(v2)
        
        for (i in 0 until maxOf(parts1.size, parts2.size)) {
            val num1 = parts1.getOrNull(i) ?: 0
            val num2 = parts2.getOrNull(i) ?: 0
            if (num1 != num2) {
                return num1.compareTo(num2)
            }
        }
        return 0
    }
    
    private fun extractVersionNumbers(version: String): List<Int> {
        return version.replace(Regex("[^0-9.]"), "")
            .split(".")
            .mapNotNull { it.toIntOrNull() }
    }
    
    private fun getCurrentAppVersion(): String {
        return try {
            val packageInfo: PackageInfo = context.packageManager.getPackageInfo(
                context.packageName,
                0
            )
            packageInfo.versionName ?: "0.0.0"
        } catch (e: PackageManager.NameNotFoundException) {
            "0.0.0"
        }
    }
    
    private fun showUpdateDialog(release: ReleaseInfo) {
        val currentVersion = getCurrentAppVersion()
        
        val message = buildString {
            appendLine("Version ${release.version} is available!")
            appendLine("(You have ${currentVersion})")
            appendLine()
            appendLine("Release notes:")
            appendLine(release.notes.take(500))
            if (release.notes.length > 500) {
                appendLine("...")
            }
        }
        
        AlertDialog.Builder(activity)
            .setTitle("Update Available")
            .setMessage(message)
            .setPositiveButton("Download") { _, _ ->
                // Open release page in browser
                android.content.Intent(
                    android.content.Intent.ACTION_VIEW,
                    android.net.Uri.parse(release.downloadUrl)
                ).let { activity.startActivity(it) }
            }
            .setNegativeButton("Not Now") { dialog, _ ->
                dialog.dismiss()
            }
            .setNeutralButton("Skip This Version") { _, _ ->
                preferences.edit()
                    .putString(DISMISSED_VERSION_KEY, release.version)
                    .apply()
            }
            .show()
    }
}
