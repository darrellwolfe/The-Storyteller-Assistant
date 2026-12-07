package com.storytellerassistant.mobile

internal object InboxNoteFormatter {
    fun toMarkdown(title: String, body: String): String {
        val normalizedTitle = title
            .replace('\r', ' ')
            .replace('\n', ' ')
            .replace('\t', ' ')
            .trim()
        require(normalizedTitle.isNotEmpty()) { "A note title is required." }

        val yamlTitle = normalizedTitle
            .replace("\\", "\\\\")
            .replace("\"", "\\\"")

        return buildString {
            append("---\n")
            append("type: inbox\n")
            append("title: \"$yamlTitle\"\n")
            append("status: draft\n")
            append("---\n\n")
            append(body)
            if (body.isNotEmpty() && !body.endsWith('\n')) {
                append('\n')
            }
        }
    }
}
