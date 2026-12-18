# The Storyteller Assistant

# Architecture Document

## Purpose
Defines the technical architecture for an offline-first, markdown-based story operating system.

## Core Principles
- Markdown files are the source of truth
- SQLite is a cache, not authoritative
- AI is optional
- Business logic lives in StoryEngine

## Package Structure
```text
storyteller/
├── app/
├── ui/
├── engine/
├── watcher/
├── storage/
├── models/
├── ai/
└── tests/
```

## Core Components
### StoryEngine
- Load project
- Build graph
- Query relationships
- Build AI context

### MetadataParser
- Parse frontmatter
- Convert markdown into models
- Infer missing entity types from configured top-level project folders, including
  nested subfolders, while preserving explicit frontmatter types

### GraphManager
- Maintain entity relationships
- Support graph queries

### TimelineBuilder
- Generate an ordered, read-only timeline from scene metadata
- Supply one report to both the visual QGraphics scene and the detail table
- Render scene cards with story day, POV, character/location counts, warnings,
  and gap callouts
- Emit scene selection from either view without persisting timeline layout
- Report missing or invalid metadata, unresolved entity references, and gaps between story days
- Keep timeline warnings derived from Markdown instead of persisting them

### CharacterDashboard
- Calculate scene appearances from character and POV metadata
- Include case-insensitive whole-name mentions from scene prose as read-only
  "Mentioned in text" appearances without modifying Markdown or metadata
- Summarize related locations and plotlines without persisting generated data
- Keep a character selector independent from the currently edited entity

### PlotlineArcTracking
- Represent a plotline as a normal Markdown entity with optional project-defined
  arc metadata and a parent or nested-arc relationship
- Represent scene-to-plotline beat assignments as optional metadata on the scene
  or as a dedicated plotline event, never as prose-derived state
- Support project-configurable milestone definitions (for example Hook,
  Inciting Incident, Midpoint, Climax, Resolution) without requiring them
- Build swimlane, plotline-detail, character-arc, and milestone views as
  deterministic in-memory reports
- Filter and cross-filter by plotline, character, location, story day, beat,
  status, and ordering
- Detect only advisory warnings derived from the indexed Markdown state

### CharacterProgression
- Represent progression as dedicated, character-linked Markdown entities, not
  dense scene metadata
- Store project-defined column schemas and user-edited column values in Markdown
  frontmatter or a normalized Markdown table; SQLite remains only a cache
- Support flexible user-authored columns and simple value types: text, number,
  rank, date, scene reference, and ability or item reference
- Provide row operations for adding progression snapshots or changes and column
  operations for adding, renaming, reordering, hiding, filtering, and deleting
- Resolve a character's progression state from ordered rows and optional scene
  or story-day cutoffs
- Generate character charts and multi-character comparisons from the indexed
  progression state without persisting generated values
- Reuse the existing editor/save/watcher/conflict behavior and the Android
  Markdown access model so progression remains readable and editable outside the
  desktop UI

### RelationshipExplorer
- Present direct relationships generated from scene frontmatter
- Preserve separate relationship kinds between the same pair of entities
- Keep an item selector independent from the currently edited entity

### ContextBuilder
- Assemble a deterministic, non-persisted preview from a selected entity and optional direct relationships
- Let users exclude related items or Markdown body text
- Keep copying explicit; do not make AI or network requests

### ReviewMode
- Navigate scenes in story-day order
- Display current timeline warnings and scene prose read-only
- Persist review notes as separate Markdown files under `.storyteller/review-notes`
- Keep review notes outside the disposable SQLite cache and scene documents

### WritingStatistics
- Calculate word, character, paragraph, sentence, reading-time, and common-word
  metrics for a scene or the complete scene manuscript.
- Aggregate only entities whose type is `scene` or `scenes`.
- Read project target word count from `storyteller.json` and calculate remaining
  words and completion without persisting generated metrics.

### ManuscriptAssembly
- Assemble scenes in story-day order, then manual sort order and title as stable
  fallbacks.
- Export selected entities or a complete scene manuscript to Markdown, plain
  text, or DOCX.
- Add optional manuscript title, copyright, and dedication front pages.
- Preserve source Markdown scenes; export and assembly are non-mutating.

### ProjectStarterAndRecovery
- Create a guided starter project with linked character, location, plotline,
  and two scene entities.
- Write timestamped ZIP backups outside the project root, excluding disposable
  SQLite cache files while retaining Markdown, assets, review notes, and project
  configuration.
- Validate backup paths and project configuration before restoring, create a
  safety backup first, and copy restored files without importing cache data.

### OfflineSpelling
- Scan scene and entity Markdown bodies with a local English dictionary.
- Preserve project-specific custom words under `.storyteller/dictionary.txt`.
- Preserve personal custom words under the user's `.storyteller/dictionary.txt`.
- Return misspelled words, frequencies, and local suggestions without sending
  text to an external service.

### StoryQL
- Parse a constrained local query language for entity type, metadata filters,
  ordering, and limits.
- Resolve relationships and metadata from deterministic in-memory entity data.
- Return normal StoryEntity results without network requests or file mutation.

### ProviderFolderCoauthoring
- Store optional author name and last-edit metadata in normal project
  configuration and Markdown frontmatter.
- Rely on the user's existing folder synchronization provider.
- Preserve external-change detection and explicit reload, overwrite, or
  keep-editing conflict resolution.
- Avoid proprietary collaboration servers and make Android existing-document
  editing intentionally unavailable.

### FocusMode
- Cover the application window with a distraction-free composition overlay
- Reparent the active editor instead of creating a second text model
- Preserve cursor, selection, dirty state, autosave, and external-change behavior
- Blur the normal application surface and draw an adjustable-opacity backdrop
- Adjust writing width, Focus Mode text size, and left/center/right placement
- Restore the editor's layout index and standard font appearance on exit
- Persist Focus Mode presentation settings independently from editor settings

### VoiceCapture
- Capture microphone audio through Qt Multimedia as mono 16-bit PCM WAV
- Keep recordings temporary until the user saves or discards them
- Transcribe locally through an optional, lazily imported Vosk dependency and a
  user-selected model folder; never download models or send audio remotely
- Save audio under the project's configured Assets folder in `Voice Notes` and
  create a user-reviewed Inbox Markdown note with an audio link
- Protect pending recordings during project switching and application close

### ReferenceWiki
- Load a packaged, normalized JSON catalog independently of project storage
- Group articles into expandable topic and section folders
- Provide offline search over folder names, titles, and descriptions
- Keep articles read-only and descriptive; do not connect them to project
  entities or apply them to story files
- License application source and the bundled Wiki catalog under AGPL-3.0

### AndroidCompanion
- Use Android's Storage Access Framework to select a project folder and persist
  the user's granted access
- Browse folders and Markdown documents from the selected provider
- Keep existing Markdown previews read-only; create new notes only in `Inbox`
- Use the desktop application's Inbox frontmatter format
- Delegate cloud synchronization and offline availability to the selected
  storage provider; do not upload project content or implement proprietary sync
- Keep mobile-specific Android Studio and Gradle files under `mobile/android`

### FileWatcher
- Detect create/modify/delete
- Trigger reindexing
- Debounce repeated filesystem events
- Ignore the internal cache and rebuild derived state safely

### Logging and Settings
- Write rotating application logs under the user's `.storyteller/logs` directory
- Preserve provider/model preferences and up to ten recent project paths in the
  user's `.storyteller/settings.json`
- Surface recoverable filesystem, project, and provider errors in the UI

### Release and Update Delivery
- Publish a tag-driven GitHub Release with fixed-name Windows and Android
  download assets plus a shared SHA-256 manifest
- Mark alpha and beta tags as prereleases and expose them separately to
  volunteer testers
- Check GitHub Releases manually or after a 24-hour interval in installed
  Windows builds
- Verify the downloaded installer against the Release checksum before
  offering installation
- Use a persistent Android release keystore so installed beta and stable APKs
  can be upgraded by later builds
- Serve a static GitHub Pages site from `pages/` with stable, beta, and feedback
  links
- Submit feedback through a public issue form; never transmit project content

## Storage
- Markdown files
- SQLite cache
- Entity schemas

## AI Layer
- `AIProvider` protocol with structured analysis requests and findings
- Local Ollama adapter over loopback HTTP; no cloud provider is enabled
- Provider errors are surfaced to the user; malformed model responses are rejected
- Continuity, character-consistency, and plot-tracking analysis modes
- Analysis is user-triggered after context preview and explicit approval
- Findings are advisory and are never written to Markdown
- Local provider requests are validated with live Ollama smoke tests

## UI
- Compact Project menu for create/open/recent/close project and new item/folder actions
- Help menu for How to Use and About
- Use the packaged application logo for the window icon and About dialog
- Dark-first Theme selector with Dark, Light, and Sepia palettes persisted in
  application settings
- Native Qt theme styling for controls, editor surfaces, selection, and focus;
  web design tokens and Tailwind configuration live in `design/` and the
  repository root
- Full-window Focus Mode with F11/Escape access and bottom-only presentation controls
- Story Coach presents review cards and a single Start Review action; exact
  text appears in the confirmation dialog before local-only Ollama use
- Window-level `QAction` shortcuts for project creation, items, folders, save,
  open, search, spelling, Focus Mode, backup, restore, and tab navigation
- Alt-key menu mnemonics and a Help menu shortcut reference
- Project creation, opening, and closing without exiting the application
- Recent-project selector for reopening known project folders
- Folder navigator with manual Markdown file ordering
- Editor
- Type-aware editor with entity-specific fields and relationship selectors
- Timeline
- Relationship Explorer
- Review Mode
- Voice Capture
- Reference Wiki

The Android companion is a separate native application under `mobile/android`.
Its first milestone uses the system document provider for project access,
shows Markdown read-only, and creates new Inbox notes. Provider-specific sync
behavior is outside the app's control.

The initial timeline view is read-only. Scene ordering is derived from each
scene's `story_day` frontmatter value, and warnings are recalculated from
Markdown whenever the project is indexed. Continuity warnings also flag
POV, character, location, or plotline names that do not resolve to a matching
project entity.

The project navigator mirrors project folders. Moving a Markdown file changes
its path, while reordering Markdown files in one folder updates their
`sort_order` frontmatter. User-created folders are ordinary project folders.

Entity types are created in the corresponding configured project folder.
Relationship fields are selected from indexed entities; reclassifying an item
updates its frontmatter type and moves it to the matching folder.

The Story Coach workflow uses the internal context builder to derive a selected
Markdown entity and its direct graph relationships. That implementation detail
is not exposed as a separate tab; its exact text is shown in one confirmation
dialog before the user starts the local review.

Review Mode reads scenes and warnings from the derived timeline. Review notes
are separate project Markdown sidecars stored under `.storyteller/review-notes`;
they are excluded from normal entity indexing and do not modify scene files.

AI analysis uses either the selected entity and its direct links or an
explicitly chosen whole-project context. The exact context is previewed before
the user approves a request to the local Ollama service. Analysis output is
restricted to diagnostic observations, evidence, and questions; it cannot
modify project content.
