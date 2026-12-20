As a novelist, I want to create scenes independently, so that I can reorganize my story without copying text.

As a writer, I want metadata fields exposed through dropdowns, so that I never need to edit YAML manually.

As a power user, I want access to the underlying markdown files, so that I retain ownership of my content.

As a writer, I want to close the current project without exiting the application, so that I can clear the workspace or move on to another project.

As a writer, I want to reopen one of my recent projects quickly, so that I can return to ongoing work without browsing for its folder each time.

AI: As a geek minded yet purist creative, I want to use AI when I see fit for editing, pointing out story holes and flaws, and as an assistant. Under no circumstances should AI ever write my story for me, not even a senetence. AI can act as an editor speaking to the craft elements, but never write for me. 

## Phase 3 AI behavior boundary

AI may provide evidence-based analysis, editorial observations, and questions
for the author. It must not generate, rewrite, paraphrase, continue, or suggest
replacement story prose, dialogue, plot events, or character actions. Analysis
is optional, user-triggered, and never writes to Markdown files. The initial
provider is local Ollama; project text is shown for review and requires
explicit approval before it is sent to the local service.

The Story Coach interface uses a non-technical review-card flow: choose the
kind and depth of help, select Start Review, and confirm in one dialog that
shows the exact text. Ollama setup lists installed models
without sending project content, prevents known-missing models from running,
and explains recovery steps in plain language. The internal context-building
mechanism is not exposed as a separate user-facing tab.

## Phase 4 Review Mode

Review Mode presents scenes in story-day order, shows their current timeline
warnings, and keeps scene prose read-only. User-authored review notes are stored
as separate Markdown files under the project's `.storyteller/review-notes`
directory and never modify scene prose or metadata.

Character dashboards derive scene appearances from POV metadata, character
metadata, and exact whole-name mentions in scene prose. Prose-derived
appearances are marked as text mentions and never add or rewrite scene metadata.

## Phase 4 Voice Capture

Voice Capture lets a user explicitly record a voice note, transcribe it with a
locally selected Vosk model, review and edit the transcript, and save it as an
Inbox Markdown note linked to its WAV recording under `Assets/Voice Notes`.
Audio stays on the user's device; the app does not download speech models or
send recordings to a remote service. Recording and audio-note saving do not
require the optional Vosk dependency. Pending recordings must be saved,
discarded, or canceled before closing or switching projects.

## Phase 4 Android Companion

The Android companion opens a user-selected project folder through Android's
Storage Access Framework and remembers the granted folder access. It browses
Markdown files as read-only previews and creates new `Inbox` Markdown notes
without changing existing story documents. Notes use the desktop app's `type`,
`title`, and `status` frontmatter fields.

The app does not implement a cloud service or upload project content. Sync and
offline availability are provided by the selected Android storage provider,
when supported. Provider write limitations and access errors must be shown to
the user. The app must preserve the product's human-authorship boundary and
must not generate story prose.

## Reference Wiki

The application includes an offline, searchable reference library for writing
craft and worldbuilding. It is available without opening a project and does
not modify project files or apply entries to a story. Articles are descriptive
learning context, not required steps or universal rules. The initial collection
covers genres and subgenres, genre conventions, character archetypes, story
archetypes, magic-system design, character arcs, and writing techniques.
The application and bundled Wiki catalog are licensed together under
AGPL-3.0. Imported legacy data excludes unattributed excerpts, quotations, and
planning worksheets.
Wiki articles are browseable in expandable folders by topic and section, with
search across folder names, article titles, and descriptions.

## Application Menus

The compact top menu bar groups project creation, opening, recent projects,
closing, and new item/folder actions under **Project**. **Help** provides
**How to Use** and **About**. The theme selector remains visible in the top
toolbar with larger text and control dimensions for readability. It defaults
to a dark navy-and-antique-gold theme and offers Light and Sepia alternatives.
The About dialog displays the current replaceable placeholder logo.

## Phase 5 Writing Statistics and Publishing

The application reports scene and manuscript statistics for scene Markdown
bodies when the user opens the Statistics tab or saves. Counts include words, characters, paragraphs, sentences,
average paragraph and sentence length, the top 20 common words, and reading
time. Manuscript totals exclude frontmatter and non-scene entity bodies.

Projects may define a target word count in `storyteller.json`. The UI displays
completion and remaining words without modifying scene files.

The Timeline offers both a graphical story-day canvas and the original table.
The graphical canvas displays scene day, title, POV, character/location counts,
warnings, and story-day gaps from the same deterministic metadata report. Both
views open the selected scene in the editor and remain synchronized.

Users may import Markdown or plain text and export selected items or assembled
scenes as Markdown, plain text, or DOCX. Manuscript exports support title,
copyright, and dedication front pages and never alter source scene Markdown.

## Phase 5 Guided Start and Recovery

The application provides a starter project that demonstrates entity types,
metadata, relationships, scene navigation, timeline behavior, and review
workflows. Users may create timestamped project ZIP backups and restore an
archive after validation. Restore creates a safety backup before replacing
project files and excludes disposable SQLite cache data.

## Phase 5 Offline Spelling

The application provides an on-demand local English spelling check for the
selected item body. It supports project dictionaries and a personal dictionary
and does not upload text or rely on an external spelling service.

## Phase 5 StoryQL and Publishing Preview

The application supports deterministic local StoryQL queries over indexed
entities, including entity selection, metadata WHERE clauses, story-day or
text ordering, and result limits. Manuscript preview renders the ordered scene
assembly with configured title, copyright, and dedication front pages without
modifying scene files.

## Phase 5 Provider-Folder Coauthoring

Collaboration uses existing synced folders rather than a proprietary hosted
service. Users may set an author name, saved Markdown metadata identifies the
last editor and edit time, and external file changes trigger reload, overwrite,
or keep-editing conflict choices. The Android companion remains intentionally
read-only for existing story documents.

## Phase 6 Plotline and Character Progression

Plotlines may be viewed as swimlanes with optional project-defined
milestones such as Hook, Inciting Incident, Midpoint, Climax, and Resolution.
Users may choose no milestones for simple stories or add custom milestone names
and scene beat assignments for complex stories.

Character power and progression must not be forced into scene metadata or a
fixed stat layout. The application provides a dedicated, editable progression
table for each character or for a selected character group. A project may define
an arbitrary set of columns, choose a simple Power and Abilities layout, or
create ten or more LitRPG-style columns.

Users may add, rename, reorder, hide, filter, and delete columns and rows.
Rows may describe snapshots or changes in power, stats, abilities, skills,
classes, items, magic ranks, or user-defined concepts, with optional scene and
story-day links and a reason. Desktop remains the primary editing experience;
Android may view and edit progression data after the desktop model is stable.

## Focus Mode

Pressing F11 opens an in-application composition overlay for the selected
Markdown item. The normal interface is blurred and dimmed behind the active
writing editor, which remains the same document and editor used by standard
mode. A compact bottom toolbar controls writing width, text size, left/center/
right placement, and background opacity. F11 or Escape exits Focus Mode.

Focus Mode preferences persist between sessions, while normal editor font
preferences remain independent. Entering or leaving Focus Mode never changes
story text, metadata, autosave behavior, or the human-authorship boundary.

## Keyboard Navigation

The desktop interface provides platform-standard and Windows-familiar keyboard
shortcuts for common project and writing actions. Ctrl+N creates a new item,
Ctrl+Shift+N creates a folder, Ctrl+O opens a project, Ctrl+S saves, Ctrl+F
focuses project search, F7 checks spelling, and F11 toggles Focus Mode.

Project, View, and Help menus provide Alt-key mnemonics. Users can cycle enabled
editor tabs with Ctrl+Page Up and Ctrl+Page Down, and open a complete shortcut
reference from Help > Keyboard Shortcuts. Standard text-editing controls remain
available in writing fields.

## Release Delivery and Updates

Users must be able to download a Windows installer and Android APK from one
public project website. Official tagged releases include a SHA-256 manifest.
Installed Windows applications check for updates on request and automatically
check once per calendar quarter. Stable users do not receive prereleases by
default; volunteers may opt into alpha/beta updates.

An update is never installed without explicit permission. The installer is
verified before launch, and update checks must not send project text, logs, or
metadata. Android receives updates through a separately downloaded APK signed
with the project's persistent release key.

The application provides a Feedback action that opens a GitHub issue form.
Submission requires the user's GitHub account and explicitly warns against
including private story content or credentials.
