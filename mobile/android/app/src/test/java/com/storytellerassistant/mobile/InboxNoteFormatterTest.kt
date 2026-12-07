package com.storytellerassistant.mobile

import org.junit.Assert.assertEquals
import org.junit.Test

class InboxNoteFormatterTest {
    @Test
    fun writesDesktopCompatibleInboxFrontmatterAndPreservesBody() {
        val markdown = InboxNoteFormatter.toMarkdown("Chapter thought", "A note for later.")

        assertEquals(
            "---\n" +
                "type: inbox\n" +
                "title: \"Chapter thought\"\n" +
                "status: draft\n" +
                "---\n\n" +
                "A note for later.\n",
            markdown,
        )
    }

    @Test
    fun quotesYamlSpecialCharactersAndKeepsTitleOnOneLine() {
        val markdown = InboxNoteFormatter.toMarkdown("A: \"quoted\"\nidea", "Body")

        assertEquals(
            "---\n" +
                "type: inbox\n" +
                "title: \"A: \\\"quoted\\\" idea\"\n" +
                "status: draft\n" +
                "---\n\n" +
                "Body\n",
            markdown,
        )
    }

    @Test
    fun rejectsBlankTitle() {
        try {
            InboxNoteFormatter.toMarkdown(" \n ", "Body")
        } catch (error: IllegalArgumentException) {
            assertEquals("A note title is required.", error.message)
            return
        }
        throw AssertionError("A blank note title should be rejected.")
    }
}
