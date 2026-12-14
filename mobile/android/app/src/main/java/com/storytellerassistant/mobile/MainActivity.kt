package com.storytellerassistant.mobile

import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.text.InputType
import android.view.Gravity
import android.view.WindowInsets
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import java.io.IOException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class MainActivity : Activity() {
    private var storage: ProjectDocumentTree? = null
    private val folderStack = mutableListOf<String>()
    private var statusMessage: String = "Open a project folder to browse its Markdown files."
    private var cloudStorageManager: CloudStorageManager? = null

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
    }

    @Deprecated("The Storage Access Framework picker returns its result through this callback.")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != REQUEST_PROJECT_FOLDER || resultCode != RESULT_OK) {
            return
        }

        val resultData = data
        val selectedUri = resultData?.data
        if (resultData == null || selectedUri == null) {
            showMessage("The folder picker did not return a project folder.")
            return
        }

        val hasReadGrant = resultData.flags and Intent.FLAG_GRANT_READ_URI_PERMISSION != 0
        val hasWriteGrant = resultData.flags and Intent.FLAG_GRANT_WRITE_URI_PERMISSION != 0
        if (!hasReadGrant) {
            showMessage("Android did not grant read access to that project folder.")
            return
        }
        try {
            if (hasWriteGrant) {
                contentResolver.takePersistableUriPermission(
                    selectedUri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION,
                )
            } else {
                contentResolver.takePersistableUriPermission(
                    selectedUri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION,
                )
            }
        } catch (error: SecurityException) {
            showMessage("Android did not grant lasting access to that folder: ${error.message}")
            return
        }

        val selectedStorage = ProjectDocumentTree(contentResolver, selectedUri)
        storage = selectedStorage
        folderStack.clear()
        folderStack += selectedStorage.rootDocumentId
        getSharedPreferences(PREFERENCES_NAME, MODE_PRIVATE)
            .edit()
            .putString(PROJECT_URI_KEY, selectedUri.toString())
            .apply()
        statusMessage = "Project folder opened. Cloud syncing is handled by its storage provider."
        renderProject()
    }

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

    private fun renderProject() {
        val projectStorage = storage
        if (projectStorage == null || folderStack.isEmpty()) {
            renderHome()
            return
        }

        val root = createPage("Project")
        val toolbar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        if (folderStack.size > 1) {
            toolbar.addView(makeButton("Up") {
                folderStack.removeAt(folderStack.lastIndex)
                renderProject()
            }, weightedLayoutParams())
        }
        toolbar.addView(makeButton("New Inbox note") { showNewNoteDialog() }, weightedLayoutParams())
        toolbar.addView(makeButton("Change folder") { openProjectFolderPicker() }, weightedLayoutParams())
        root.addView(toolbar)

        val currentFolder = folderStack.last()
        val entries = try {
            projectStorage.listChildren(currentFolder)
        } catch (error: IOException) {
            statusMessage = error.message ?: "Could not list this project folder."
            emptyList()
        } catch (error: SecurityException) {
            statusMessage = "Android no longer grants access to this folder: ${error.message}"
            emptyList()
        } catch (error: UnsupportedOperationException) {
            statusMessage = "This storage provider does not support listing this folder."
            emptyList()
        }

        addText(root, "Folders and Markdown notes")
        addStatus(root)
        val list = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }
        if (entries.isEmpty()) {
            addText(list, "No Markdown files or folders here yet.")
        } else {
            entries.forEach { entry ->
                val label = if (entry.isDirectory) "Folder  ·  ${entry.displayName}"
                else "Markdown  ·  ${entry.displayName}"
                list.addView(makeButton(label) {
                    if (entry.isDirectory) {
                        folderStack += entry.documentId
                        statusMessage = ""
                        renderProject()
                    } else {
                        showMarkdown(entry)
                    }
                })
            }
        }
        val scrollView = ScrollView(this).apply {
            addView(list)
        }
        root.addView(scrollView, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            0,
            1f,
        ))
        setContentView(root)
    }

    private fun showMarkdown(document: ProjectDocument) {
        val projectStorage = storage ?: return
        val markdown = try {
            projectStorage.readMarkdown(document.documentId)
        } catch (error: IOException) {
            showMessage(error.message ?: "Could not read this Markdown file.")
            return
        } catch (error: SecurityException) {
            showMessage("Android no longer grants access to this file: ${error.message}")
            return
        } catch (error: UnsupportedOperationException) {
            showMessage("This storage provider cannot read this file.")
            return
        }

        val root = createPage(document.displayName)
        root.addView(makeButton("Back to project") { renderProject() })
        addText(root, "Read-only preview")
        val content = TextView(this).apply {
            text = markdown
            textSize = 16f
            setTextColor(COLOR_TEXT)
            setTextIsSelectable(true)
            setPadding(dp(16), dp(12), dp(16), dp(12))
            background = roundedBackground(COLOR_SURFACE)
            typeface = Typeface.create("sans-serif", Typeface.NORMAL)
        }
        root.addView(ScrollView(this).apply { addView(content) }, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            0,
            1f,
        ))
        setContentView(root)
    }

    private fun showNewNoteDialog() {
        if (storage == null) {
            showMessage("Open a project folder before creating an Inbox note.")
            return
        }

        val fields = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(8), dp(20), 0)
        }
        val titleInput = EditText(this).apply {
            hint = "Note title"
            setSingleLine(true)
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
        }
        val bodyInput = EditText(this).apply {
            hint = "Write your note"
            gravity = Gravity.TOP
            minLines = 6
            inputType = InputType.TYPE_CLASS_TEXT or
                InputType.TYPE_TEXT_FLAG_MULTI_LINE or
                InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
        }
        fields.addView(titleInput)
        fields.addView(bodyInput)

        val dialog = AlertDialog.Builder(this)
            .setTitle("New Inbox note")
            .setView(fields)
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Save", null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val title = titleInput.text.toString()
                if (title.isBlank()) {
                    titleInput.error = "Enter a title."
                    return@setOnClickListener
                }
                val projectStorage = storage ?: return@setOnClickListener
                try {
                    val created = projectStorage.createInboxNote(title, bodyInput.text.toString())
                    statusMessage = "Saved ${created.displayName} to Inbox."
                    dialog.dismiss()
                    renderProject()
                } catch (error: IllegalArgumentException) {
                    titleInput.error = error.message
                } catch (error: IOException) {
                    statusMessage = error.message ?: "Could not save the Inbox note."
                    dialog.dismiss()
                    showMessage(statusMessage)
                } catch (error: SecurityException) {
                    statusMessage = "Android did not allow writing to this project folder: ${error.message}"
                    dialog.dismiss()
                    showMessage(statusMessage)
                } catch (error: UnsupportedOperationException) {
                    statusMessage = "This storage provider does not support writing to the project folder."
                    dialog.dismiss()
                    showMessage(statusMessage)
                }
            }
        }
        dialog.show()
    }

    private fun openProjectFolderPicker() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).apply {
            addFlags(
                Intent.FLAG_GRANT_READ_URI_PERMISSION or
                    Intent.FLAG_GRANT_WRITE_URI_PERMISSION or
                    Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION,
            )
        }
        try {
            @Suppress("DEPRECATION")
            startActivityForResult(intent, REQUEST_PROJECT_FOLDER)
        } catch (error: ActivityNotFoundException) {
            showMessage("No Android file picker is available to choose a project folder.")
        }
    }

    private fun openCloudStoragePicker() {
        val tokenStorage = SecureTokenStorage(this)
        cloudStorageManager = CloudStorageManager(this, this, tokenStorage)
        
        cloudStorageManager?.showCloudStorageSelector { provider, _ ->
            when (provider) {
                CloudProvider.LocalDevice -> {
                    openProjectFolderPicker()
                }
                CloudProvider.GoogleDrive, CloudProvider.OneDrive, 
                CloudProvider.Dropbox, CloudProvider.Box -> {
                    // For cloud providers, use Storage Access Framework which supports them
                    openCloudProjectFolderPicker(provider)
                }
                CloudProvider.iCloud -> {
                    showMessage("iCloud is not yet supported on Android.")
                }
            }
        }
    }
    
    private fun openCloudProjectFolderPicker(provider: CloudProvider) {
        when (provider) {
            CloudProvider.OneDrive -> openOneDrivePicker()
            CloudProvider.Dropbox -> openDropboxPicker()
            CloudProvider.Box -> openBoxPicker()
            else -> openGenericCloudPicker()
        }
    }
    
    private fun openOneDrivePicker() {
        // Check if OneDrive is installed and suggest authenticating first
        try {
            val oneDriveIntent = packageManager.getLaunchIntentForPackage("com.microsoft.skydrive")
            if (oneDriveIntent != null) {
                AlertDialog.Builder(this)
                    .setTitle("OneDrive Setup Required")
                    .setMessage("To use OneDrive with Storyteller:\n\n" +
                        "1. Open OneDrive and sign in\n" +
                        "2. Make sure you can access your files in the app\n" +
                        "3. Return to Storyteller and select OneDrive again\n\n" +
                        "For now, you can use:\n• Google Drive (fully supported)\n• Local Device Storage")
                    .setPositiveButton("Open OneDrive") { _, _ ->
                        startActivity(oneDriveIntent)
                    }
                    .setNegativeButton("Cancel", null)
                    .show()
            } else {
                showMessage("OneDrive app is not installed. Install it from Google Play Store first.")
            }
        } catch (e: Exception) {
            showMessage("Error: Could not launch OneDrive. ${e.message}")
        }
    }
    
    private fun openDropboxPicker() {
        // Check if Dropbox is installed and suggest authenticating first
        try {
            val dropboxIntent = packageManager.getLaunchIntentForPackage("com.dropbox.android")
            if (dropboxIntent != null) {
                AlertDialog.Builder(this)
                    .setTitle("Dropbox Setup Required")
                    .setMessage("To use Dropbox with Storyteller:\n\n" +
                        "1. Open Dropbox and sign in\n" +
                        "2. Make sure you can access your files in the app\n" +
                        "3. Return to Storyteller and select Dropbox again\n\n" +
                        "For now, you can use:\n• Google Drive (fully supported)\n• Local Device Storage")
                    .setPositiveButton("Open Dropbox") { _, _ ->
                        startActivity(dropboxIntent)
                    }
                    .setNegativeButton("Cancel", null)
                    .show()
            } else {
                showMessage("Dropbox app is not installed. Install it from Google Play Store first.")
            }
        } catch (e: Exception) {
            showMessage("Error: Could not launch Dropbox. ${e.message}")
        }
    }
    
    private fun openBoxPicker() {
        // Check if Box is installed and suggest authenticating first
        try {
            val boxIntent = packageManager.getLaunchIntentForPackage("com.box.android")
            if (boxIntent != null) {
                AlertDialog.Builder(this)
                    .setTitle("Box Setup Required")
                    .setMessage("To use Box with Storyteller:\n\n" +
                        "1. Open Box and sign in\n" +
                        "2. Make sure you can access your files in the app\n" +
                        "3. Return to Storyteller and select Box again\n\n" +
                        "For now, you can use:\n• Google Drive (fully supported)\n• Local Device Storage")
                    .setPositiveButton("Open Box") { _, _ ->
                        startActivity(boxIntent)
                    }
                    .setNegativeButton("Cancel", null)
                    .show()
            } else {
                showMessage("Box app is not installed. Install it from Google Play Store first.")
            }
        } catch (e: Exception) {
            showMessage("Error: Could not launch Box. ${e.message}")
        }
    }
    
    private fun openGenericCloudPicker() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE).apply {
            addFlags(
                Intent.FLAG_GRANT_READ_URI_PERMISSION or
                    Intent.FLAG_GRANT_WRITE_URI_PERMISSION or
                    Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION,
            )
        }
        try {
            @Suppress("DEPRECATION")
            startActivityForResult(intent, REQUEST_PROJECT_FOLDER)
        } catch (error: ActivityNotFoundException) {
            showMessage("Android file picker not available.")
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

    @Suppress("DEPRECATION")
    private fun createPage(title: String): LinearLayout {
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(20), dp(20), dp(20))
            setBackgroundColor(COLOR_BACKGROUND)
            setOnApplyWindowInsetsListener { view, insets ->
                val left: Int
                val top: Int
                val right: Int
                val bottom: Int
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    val safeInsets = insets.getInsets(
                        WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout(),
                    )
                    left = safeInsets.left
                    top = safeInsets.top
                    right = safeInsets.right
                    bottom = safeInsets.bottom
                } else {
                    left = insets.systemWindowInsetLeft
                    top = insets.systemWindowInsetTop
                    right = insets.systemWindowInsetRight
                    bottom = insets.systemWindowInsetBottom
                }
                view.setPadding(
                    dp(20) + left,
                    dp(20) + top,
                    dp(20) + right,
                    dp(20) + bottom,
                )
                insets
            }
        }
        val heading = TextView(this).apply {
            text = title
            textSize = 28f
            typeface = Typeface.create("serif", Typeface.BOLD)
            setTextColor(COLOR_TEXT)
            setPadding(0, 0, 0, dp(12))
        }
        root.addView(heading)
        return root
    }

    private fun addText(parent: LinearLayout, text: String) {
        parent.addView(TextView(this).apply {
            this.text = text
            textSize = 15f
            setTextColor(COLOR_SECONDARY_TEXT)
            setPadding(0, dp(6), 0, dp(8))
        })
    }

    private fun addStatus(parent: LinearLayout) {
        if (statusMessage.isBlank()) {
            return
        }
        parent.addView(TextView(this).apply {
            text = statusMessage
            textSize = 14f
            setTextColor(COLOR_GOLD)
            setPadding(0, dp(4), 0, dp(12))
        })
    }

    private fun makeButton(label: String, onClick: () -> Unit): Button {
        return Button(this).apply {
            text = label
            isAllCaps = false
            setTextColor(COLOR_TEXT)
            background = roundedBackground(COLOR_SURFACE_ELEVATED)
            setPadding(dp(12), dp(8), dp(12), dp(8))
            setOnClickListener { onClick() }
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT,
            ).apply {
                bottomMargin = dp(8)
            }
        }
    }

    private fun roundedBackground(color: Int): GradientDrawable {
        return GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(10).toFloat()
            setStroke(dp(1), COLOR_BORDER)
        }
    }

    private fun weightedLayoutParams(): LinearLayout.LayoutParams {
        return LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f).apply {
            marginEnd = dp(4)
        }
    }

    private fun showMessage(message: String) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show()
    }

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density).toInt()

    private companion object {
        const val PREFERENCES_NAME = "mobile-project"
        const val PROJECT_URI_KEY = "project-tree-uri"
        const val PROJECT_PROVIDER_KEY = "project-provider"
        const val REQUEST_PROJECT_FOLDER = 1001

        val COLOR_BACKGROUND = android.graphics.Color.rgb(18, 24, 38)
        val COLOR_SURFACE = android.graphics.Color.rgb(26, 34, 51)
        val COLOR_SURFACE_ELEVATED = android.graphics.Color.rgb(36, 48, 71)
        val COLOR_TEXT = android.graphics.Color.rgb(245, 241, 232)
        val COLOR_SECONDARY_TEXT = android.graphics.Color.rgb(185, 192, 204)
        val COLOR_GOLD = android.graphics.Color.rgb(212, 162, 76)
        val COLOR_BORDER = android.graphics.Color.rgb(50, 64, 86)
    }
}
