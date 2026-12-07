package com.storytellerassistant.mobile

import android.content.ContentResolver
import android.net.Uri
import android.provider.DocumentsContract
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

internal data class ProjectDocument(
    val documentId: String,
    val displayName: String,
    val isDirectory: Boolean,
)

internal class ProjectDocumentTree(
    private val contentResolver: ContentResolver,
    private val treeUri: Uri,
) {
    val rootDocumentId: String = DocumentsContract.getTreeDocumentId(treeUri)

    fun listChildren(parentDocumentId: String): List<ProjectDocument> {
        val childrenUri = DocumentsContract.buildChildDocumentsUriUsingTree(treeUri, parentDocumentId)
        val projection = arrayOf(
            DocumentsContract.Document.COLUMN_DOCUMENT_ID,
            DocumentsContract.Document.COLUMN_DISPLAY_NAME,
            DocumentsContract.Document.COLUMN_MIME_TYPE,
        )
        val cursor = contentResolver.query(childrenUri, projection, null, null, null)
            ?: throw IOException("The selected storage provider could not list this folder.")

        cursor.use {
            val idColumn = it.getColumnIndex(DocumentsContract.Document.COLUMN_DOCUMENT_ID)
            val nameColumn = it.getColumnIndex(DocumentsContract.Document.COLUMN_DISPLAY_NAME)
            val mimeColumn = it.getColumnIndex(DocumentsContract.Document.COLUMN_MIME_TYPE)
            if (idColumn < 0 || nameColumn < 0 || mimeColumn < 0) {
                throw IOException("The selected storage provider returned incomplete file information.")
            }

            val documents = mutableListOf<ProjectDocument>()
            while (it.moveToNext()) {
                val documentId = it.getString(idColumn) ?: continue
                val displayName = it.getString(nameColumn) ?: continue
                val isDirectory =
                    it.getString(mimeColumn) == DocumentsContract.Document.MIME_TYPE_DIR
                if (isDirectory || displayName.endsWith(".md", ignoreCase = true)) {
                    documents += ProjectDocument(documentId, displayName, isDirectory)
                }
            }
            return documents.sortedWith(
                compareBy<ProjectDocument> { !it.isDirectory }
                    .thenBy { it.displayName.lowercase(Locale.ROOT) },
            )
        }
    }

    fun readMarkdown(documentId: String): String {
        val documentUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, documentId)
        val input = contentResolver.openInputStream(documentUri)
            ?: throw IOException("The storage provider could not open this Markdown file.")

        input.use { stream ->
            val output = ByteArrayOutputStream()
            val buffer = ByteArray(8 * 1024)
            while (true) {
                val count = stream.read(buffer)
                if (count < 0) {
                    break
                }
                if (output.size() + count > MAX_MARKDOWN_BYTES) {
                    throw IOException("This file is larger than the 2 MB mobile preview limit.")
                }
                output.write(buffer, 0, count)
            }
            return output.toString(Charsets.UTF_8.name())
        }
    }

    fun createInboxNote(title: String, body: String): ProjectDocument {
        val rootChildren = listChildren(rootDocumentId)
        val inbox = rootChildren.firstOrNull {
            it.isDirectory && it.displayName.equals("Inbox", ignoreCase = true)
        } ?: createInboxDirectory()

        val existingNames = listChildren(inbox.documentId)
            .map { it.displayName.lowercase(Locale.ROOT) }
            .toHashSet()
        val baseName = "${FILE_TIMESTAMP.format(LocalDateTime.now())}-${safeFileName(title)}"
        var fileName = "$baseName.md"
        var suffix = 2
        while (fileName.lowercase(Locale.ROOT) in existingNames) {
            fileName = "$baseName-$suffix.md"
            suffix += 1
        }

        val folderUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, inbox.documentId)
        val noteUri = DocumentsContract.createDocument(
            contentResolver,
            folderUri,
            "text/markdown",
            fileName,
        ) ?: throw IOException("The storage provider could not create the Inbox note.")

        val output = contentResolver.openOutputStream(noteUri, "wt")
            ?: throw IOException("The storage provider could not write the Inbox note.")
        output.bufferedWriter(Charsets.UTF_8).use {
            it.write(InboxNoteFormatter.toMarkdown(title, body))
        }

        return ProjectDocument(
            DocumentsContract.getDocumentId(noteUri),
            fileName,
            isDirectory = false,
        )
    }

    private fun createInboxDirectory(): ProjectDocument {
        val rootUri = DocumentsContract.buildDocumentUriUsingTree(treeUri, rootDocumentId)
        val inboxUri = DocumentsContract.createDocument(
            contentResolver,
            rootUri,
            DocumentsContract.Document.MIME_TYPE_DIR,
            "Inbox",
        ) ?: throw IOException("The storage provider could not create the Inbox folder.")
        return ProjectDocument(
            DocumentsContract.getDocumentId(inboxUri),
            "Inbox",
            isDirectory = true,
        )
    }

    private fun safeFileName(title: String): String {
        val safeName = title
            .replace(Regex("[\\\\/:*?\"<>|\\p{Cntrl}]"), "-")
            .trim()
            .trim('.', ' ')
            .take(80)
            .trimEnd('.', ' ')
        return safeName.ifBlank { "Note" }
    }

    private companion object {
        const val MAX_MARKDOWN_BYTES = 2 * 1024 * 1024
        val FILE_TIMESTAMP: DateTimeFormatter = DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss")
    }
}
