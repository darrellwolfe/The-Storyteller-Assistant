# The Storyteller Assistant

# Product Roadmap

## Phase 1 - MVP
- Project creation
- Markdown storage
- Metadata editor
- File watching
- Relationship graph
- Search
- Scene editor
- [x] Type-specific creation for scenes, characters, locations, plotlines,
  research, and inbox notes
- [x] Dropdown-based type, status, POV, and relationship metadata editing
- [x] Type-aware editor forms for scenes, characters, and other entity types

## Phase 2
- Timeline view
- Character dashboard
- Relationship explorer
- [x] Deterministic selected-item preview integrated into the guided AI review
- [x] Plain-language Story Coach review cards and one Start Review action

### Phase 2A - Timeline foundation
- [x] Read-only timeline ordered by story day
- [x] Graphical story-day timeline with a switch back to the table view
- [x] Show missing/invalid story days and missing POV, characters, or locations
- [x] Detect gaps between assigned story days
- [x] Open a timeline scene in the editor
- [x] Drag-and-drop ordering persisted to Markdown metadata
- [x] Project tree with user-created folders and drag-to-move files
- [x] Flag scene POV, character, location, and plotline references that do not resolve to project entities

### Phase 2B - Character dashboard
- [x] Edit user-authored character description and biography
- [x] Calculate character scene appearances, locations, and plotlines
- [x] Open a scene from the character appearance list

### Phase 2C - Relationship explorer
- [x] Explore direct links between scenes, characters, locations, and plotlines
- [x] Distinguish multiple relationship kinds between the same entities
- [x] Navigate to a linked item from the explorer

## Phase 3
- [x] Provider-neutral analysis interface and local Ollama adapter
- [x] User-reviewed exact-text preview and explicit approval before analysis
- [x] Continuity analysis
- [x] Character consistency analysis
- [x] Plot tracking
- [x] Keep findings advisory and prohibit generated/replaced story prose

## Phase 4
- [x] Android companion: choose and remember a project folder through Android's
  system picker
- [x] Browse project folders and Markdown as read-only previews
- [x] Create new Inbox notes using desktop-compatible frontmatter
- [x] Build and sideload a debug APK without Play Store registration
- [x] Voice capture with local transcription, editable transcript review, and
  linked audio stored in the project
- [x] Review Mode with story-day scene navigation and current continuity warnings
- [x] Read-only scene text and separate autosaved Markdown review notes
- [x] Offline, searchable Reference Wiki kept independent from project content

## Release Hardening
- [x] Dark-first theme selector with Light, Dark, and Sepia presets and a
  persisted preference
- [x] Debounced Markdown and asset watcher events
- [x] Autosave after typing pauses
- [x] External Markdown change detection and conflict choices
- [x] Rotating application logs and recoverable error dialogs
- [x] Persistent Ollama model setting and cancellation/discard controls
- [x] Live Ollama end-to-end verification
- [x] Fresh EXE build and Windows smoke test
- [x] Expanded CI verification
- [x] GitHub Release automation with Windows installer, Android APK, and
  published SHA-256 checksums
- [x] GitHub Pages public download site
- [x] In-app manual and daily Windows update checks with verified installs
- [x] Stable and opt-in alpha/beta release channels
- [x] In-app GitHub feedback form

## Phase 5
- [x] StoryQL
- [x] F11 Focus Mode with adjustable writing width, text size, horizontal
  placement, and background opacity
- [x] Keyboard shortcuts, Alt menu mnemonics, tab navigation, and an in-app
  shortcut reference
- [x] Collaboration features: provider-folder coauthoring with author metadata
  and external-change conflict controls
- Publishing workflows
  - [x] Scene and manuscript statistics
  - [x] Project target word count
  - [x] Markdown, plain-text, and DOCX item/manuscript export
  - [x] Markdown and plain-text import
  - [x] Manuscript title, copyright, and dedication front pages
  - [x] Guided starter project
  - [x] Timestamped project backups
  - [x] Validated backup restore with safety snapshot
  - [x] Offline spelling check with project and personal dictionaries
  - [x] Advanced publishing templates and preview

## Phase 6 - Plot Arcs and Character Progression

### Plotline and arc tracking
- [ ] Add optional plotline metadata for arc type, arc status, parent plotline,
  and a project-selectable arc milestone template
- [ ] Let projects define custom arc milestone names such as Hook, Inciting
  Incident, Midpoint, Climax, or Resolution; leave milestone use optional
- [ ] Support named scene beats that link a scene to a plotline milestone
- [ ] Add a plotline swimlane timeline with one filterable lane per plotline
- [ ] Add plotline detail views for scene order, involved characters, quiet
  periods, milestones, and unresolved or empty arcs
- [ ] Add cross-filtering by plotline, character, location, story day, beat,
  status, POV, and scene order
- [ ] Keep all graph and timeline views derived from Markdown and non-mutating

### Flexible character progression
- [ ] Add dedicated progression-table Markdown entities rather than adding
  progression fields to every scene
- [ ] Let each project define arbitrary progression table columns and editable
  column headers
- [ ] Support text, number, rank, date, scene reference, and other simple
  column types through visual controls
- [ ] Let users add, rename, reorder, hide, filter, and delete progression
  columns
- [ ] Let users add progression rows for snapshots, upgrades, losses, abilities,
  skills, classes, items, magic ranks, stats, or custom events
- [ ] Link progression rows to scenes and story days without duplicating scene
  metadata
- [ ] Add a character Power/Progression dashboard tab with current values,
  editable history, charts, and an "as of" scene or story-day filter
- [ ] Support multi-character comparison and filtering across arbitrary columns
- [ ] Keep progression and chart data in Markdown source files, with SQLite only
  as a rebuildable cache
- [ ] Provide desktop editing and viewing first, followed by Android viewing
  and editing

## Success Criteria
- Open markdown directly in VS Code
- Sync via OneDrive/Google Drive/Dropbox
- Use or ignore AI at will
- No vendor lock-in
