# Revisions

This document is append-only. Entries record project changes in chronological
order.

## v0.3.7 (Released 2026-12-19)

### Smart Entity Creation with Ctrl+N
- **Removed entity type dialog entirely** - no more popups blocking workflow
- **Ctrl+N now infers type from folder context:**
  - Scenes folder → creates Scene (Scene 1, Scene 2, etc.)
  - Characters folder → creates Character (Character 1, Character 2, etc.)
  - Locations, Plotlines, Research, etc. → creates matching type
  - Custom/unknown folders → defaults to Note type
- **Auto-generated entity names** eliminate manual naming
- **Subfolder support:** Creating in `Scenes/Act1/` creates a Scene (looks at top-level folder)
- **Type immutability:** File types stored in metadata never change when moved to different folders
- **Rapid sequential creation:** Press Ctrl+N multiple times to create entities in seconds
- Added `_infer_entity_type_from_context()` method for intelligent folder detection
- Added comprehensive SMART_ENTITY_CREATION.md documentation

### Combined with Earlier Enhancements from This Session:
- UI tab reorganization (12 tabs → 4 visible + More Tools dropdown)
- Power/Progression extract to dedicated tab
- Character column added to progression tables
- 10 blank rows auto-generated for new progressions

**Version: 0.3.7**
**GitHub Release:** https://github.com/darrellwolfe/The-Storyteller-Assistant/releases/tag/v0.3.7

## 2026-12-19 (Updated - Hotfix v2)

- **Scene Creation Hotfix:**
  - Fixed Ctrl+N to directly create scenes without showing entity type dialog
  - Added `create_scene_quick()` method that bypasses the type-selection dialog
  - Modified `keyPressEvent()` to intercept Ctrl+N and call quick scene creation
  - Now users can press Ctrl+N multiple times in rapid succession to create scenes sequentially

## 2026-12-19 (Updated)

- **UI Tab Reorganization:**
  - Reorganized main editor tabs for better UX and reduced visual clutter
  - Separated Power / Progression into its own dedicated tab (from Character Dashboard)
  - Compacted Character Dashboard display: reduced font size, removed progression section, added height constraints
  - Consolidated optional tools into single "More Tools" tab with nested tabs
  - Reduced main tab bar to 3 visible tabs + 1 optional group (Editor, Dashboard, Progression, More Tools)

- **Progression Table Improvements:**
  - Added "Character" column as default progression field (first column)
  - Added 10 blank rows by default for new character progression tables
  - Progression now shows up immediately with pre-filled structure for rapid data entry

- **Streamlined Scene Creation:**
  - Modified Ctrl+N (New Item) to auto-generate scene names
  - Scenes can now be created with just pressing Enter (auto-generates "Scene 1", "Scene 2", etc.)
  - Non-scene types still require explicit titles
  - Allows rapid sequential scene creation for outlining workflows

## 2026-12-18

- Improved Power / Progression discoverability in the Character Dashboard:
  added visible editing instructions, explicit editable-table behavior,
  alternating rows, and saved/loaded status feedback.
- Added a Mara progression example to guided starter projects so users can
  immediately see Power, Ability, Event, Story Day, Scene, and Reason fields.

- Implemented the initial Phase 6 Markdown-backed character progression model
  and flexible table data engine.
- Added custom progression columns and rows with text, number, rank, date, and
  scene-reference value types.
- Added character-dashboard editing controls for adding, renaming, hiding,
  removing, and filtering progression columns and rows.
- Added Markdown-backed plotline arc reports with swimlane-style filtering,
  plotline scene lanes, milestone beats, and optional custom milestones.
- Added starter-project plotline milestones and beat examples.
- Added provider-neutral Ollama setup fallback support for providers that expose
  model discovery without an Ollama-specific running-process method.

- Planned Phase 6 plotline arc and character progression features.
- Defined optional plotline milestones and scene beat assignments, with custom
  project-defined names such as Hook, Inciting Incident, Midpoint, Climax, and
  Resolution.
- Defined dedicated flexible progression tables separate from scene metadata,
  with user-editable columns and rows for power, stats, abilities, skills,
  classes, items, ranks, and custom concepts.
- Established desktop-first editing and chart/display work, with Android
  viewing and editing required by the feature plan.
- Recorded that all arc, progression, chart, and comparison data remains
  derived from or stored in Markdown source content rather than SQLite.

## 2026-12-17

- Identified v0.3.6 as unsigned and hardened the GitHub Release workflow so
  Windows certificate secrets are mandatory and unsigned installers cannot be
  published.
- Documented the Windows Authenticode signing requirement in the release process.
- Prepared desktop release 0.3.6 for the Windows updater asset-resolution fix.
- Updated the desktop application, package, and installer fallback versions to
  0.3.6 so a tagged release can publish the corrected updater.
- Fixed Windows update discovery so incomplete newest releases are skipped and
  the latest complete stable or beta release is selected instead.
- Updated the public download page to show a stable release only after verifying
  its Windows installer and checksum assets, using direct asset URLs.

## 2026-12-11

- Prepared release 0.3.5 with a Story Coach usability and reliability pass.
- Replaced the raw Story Coach context preview with a plain-language consent
  summary and optional user question.
- Extended Ollama review timeouts to support slow local models.
- Added detailed Ollama setup, HTTP, timeout, and worker logging.
- Added cross-platform rotating application logs and Help > Open Log Folder.
- Improved scene, relationship, spelling, Focus Mode, Story Wiki, and landing
  page behavior across the application.

## 2026-12-11

- Prepared release 0.3.4 with major project-organization and reading improvements.
- Added a dedicated Story Wiki for editable character, location, scene,
  plotline, magic system, research, and note pages.
- Renamed the bundled reference catalog to Writer Reference.
- Added Magic System as a preset entity type with a matching project folder.
- Moved Timeline into the right-side editor tabs.
- Added folder streaming so project folders display their Markdown content in
  continuous read mode.
- Added local Piper read-aloud support with bundled Joe and Kathleen voices,
  Windows TTS fallback, and an on-demand Voice selector.
- Added a prominent Focus Mode control and Read Aloud controls inside Focus Mode.
- Added right-click spelling corrections and project/personal dictionary actions.
- Added chunked Full Story Review limited to Scene content for large manuscripts.
- Limited Relationship Explorer to Characters, Locations, Scenes, and Plotlines.
- Fixed Android download links to open in the phone's browser.
- Expanded the landing page with project purpose, AI philosophy, open-source,
  README, repository, and license links.

## 2026-12-08

- Added complete media management system with support for 28 file types
  (images, audio, video, documents).
- Implemented drag-and-drop media import with automatic organization into
  category subdirectories.
- Added MediaBrowser widget with visual grid display, thumbnails, and
  category filtering.
- Added media linking to story entities via frontmatter metadata storage.
- Implemented Windows-style multi-select for scenes using Ctrl and Shift
  modifiers.
- Added range selection (Shift+Click) for selecting all items between two
  selections.
- Added toggle selection (Ctrl+Click) for adding/removing individual items.
- Added new `entities_selected` signal for reactive multi-select updates.
- Added comprehensive test suite with 24 tests for media and multi-select
  functionality.
- Updated project version to 0.3.0 to reflect feature enhancements.
- Added complete documentation for media handling and multi-select workflows.

## 2026-12-06

- Reviewed the product requirements, project vision, roadmap, architecture,
  license, and existing workspace state.
- Added the initial Python package structure for The Storyteller Assistant.
- Added project creation and opening through `storyteller.json`.
- Added Markdown/frontmatter parsing and save support.
- Added standard project directories for scenes, characters, locations,
  plotlines, research, assets, and inbox content.
- Added a rebuildable SQLite cache with entity indexing and title, body, and
  metadata search.
- Added deterministic relationship generation for characters, locations, and
  plotlines.
- Added watchdog-based external Markdown file change detection.
- Added the initial PySide6 desktop shell with project controls, navigator,
  metadata inspector, search, scene creation, and Markdown editing.
- Added focused tests for project creation, round-trip saves, external edits,
  search, and relationship generation.
- Replaced the empty README with a user-facing installation and usage guide.

## 2026-12-06

- Added VS Code launch configurations for running the application and tests.
- Added VS Code tasks for launching the application, running tests, and
  manually building a Windows EXE with PyInstaller.
- Added the optional `build` dependency extra for PyInstaller.
- Documented launching from VS Code and building a new EXE on request.
- Added a verified PyInstaller build workflow and ignored generated build,
  distribution, and spec artifacts.

## 2026-12-06

- Added a deterministic timeline model that sorts scenes by positive whole
  story day and places unassigned/invalid days last.
- Added timeline metadata warnings for missing or invalid story days, POV,
  characters, and locations, plus gap detection.
- Added a read-only Timeline tab that opens selected scenes in the editor.
- Documented the current timeline behavior and marked completed Phase 2A
  roadmap items.
- Updated the architecture document to describe timeline generation as a
  read-only derived view over Markdown metadata.
- Added timeline ordering, warning, gap, same-day scene, and engine integration
  tests.

## 2026-12-06

- Replaced the flat project list with a left-hand folder tree showing project
  folders and files.
- Added user-created nested folders and drag-to-move support for Markdown and
  other project files.
- Added drag-to-reorder support for Markdown files in a folder, persisting
  order in their frontmatter.
- Preserved the project configuration and internal SQLite cache from file
  moves and the visible navigator.
- Added engine tests for folder safety, file moves, and persistent ordering.
- Updated the README, architecture, and roadmap to describe project
  organization behavior.

## 2026-12-06

- Added type-specific creation for built-in story entities and route each type
  into its configured project folder.
- Added entity reclassification that updates Markdown type metadata and moves
  the file to its corresponding folder.
- Replaced comma-separated relationship fields with checkable dropdowns
  populated from indexed characters, locations, and plotlines.
- Added POV dropdown suggestions sourced from project characters and existing
  POV values.
- Updated the README, architecture, and roadmap to document these Phase 1
  metadata workflows.

## 2026-12-06

- Added a deterministic Character Dashboard with scene appearances derived
  from character and POV metadata.
- Added calculated location and plotline involvement without storing generated
  dashboard data in Markdown.
- Added editable character description metadata and retained the character
  Markdown body as the user-authored biography.
- Added scene navigation from character appearance rows.
- Updated the README, architecture, and roadmap for Phase 2B.
- Added tests for appearance matching, ordering, derived summaries, and
  non-mutating dashboard generation.

## 2026-12-06

- Made the editor form adapt to the selected entity type.
- Limited POV, story day, and scene relationship selectors to scene editing.
- Added type-specific labels and description fields for characters, locations,
  plotlines, research, inbox notes, and assets.
- Updated the README, architecture, and roadmap to describe the type-aware
  editor.
- Added tests for type-specific project paths and entity reclassification.

## 2026-12-06

- Added a Relationship Explorer tab for direct links to characters, scenes,
  locations, and plotlines.
- Preserved separate relationship kinds, including character appearance and
  POV, when the same entities share multiple links.
- Added double-click navigation to related entities.
- Updated the README, architecture, and roadmap for Phase 2C.
- Added tests for relationship labels, multiple links, and reverse navigation
  semantics.

## 2026-12-06

- Added a deterministic Context Builder that previews a selected Markdown item
  and its direct graph relationships without modifying project files.
- Added controls to include related items and body text, plus an explicit
  clipboard-copy action that makes no AI or network requests.
- Updated the README, architecture, and roadmap for the completed Phase 2
  Context Builder.
- Added engine and UI tests for scope, options, stable output, non-mutation,
  preview behavior, and explicit copying.

## 2026-12-06

- Extended timeline continuity warnings to identify unresolved POV, character,
  location, and plotline references against project entities.
- Matched names case-insensitively and documented the additional warnings.
- Added focused tests covering missing references and case-insensitive matches.

## 2026-12-06

- Added a provider-neutral AI analysis contract and a local-only Ollama adapter
  for structured diagnostic findings.
- Added continuity, character-consistency, and plot-tracking analysis modes.
- Added selected-item/direct-links and whole-project context previews with a
  per-run approval step; analysis results are not persisted to Markdown.
- Defined the product policy that AI may report evidence-based observations
  and questions but may not write or rewrite story prose.
- Updated the README, architecture, roadmap, product requirements, and AI
  usage guidelines for Phase 3.
- Added tests for provider output validation, bounded context, local request
  behavior, analysis prompts, and approval flow.
- Updated the project vision to distinguish planned cloud providers from the
  current local-only implementation.

## 2026-12-06

- Added stop-typing autosave and close-flush behavior.
- Added dirty-state tracking, external Markdown change detection, reload,
  overwrite, and cancel-conflict choices.
- Debounced the project watcher and expanded it to project asset events while
  ignoring the internal cache.
- Added rotating application logs, consistent UI error reporting, and local
  application settings persistence for the Ollama model.
- Added cancellation/discard controls for in-progress AI analysis.
- Added a Windows CI workflow for tests and EXE packaging.
- Appended focused watcher, settings, autosave, external-change, and AI tests.
- Verified a live local Ollama continuity request with `qwen2.5:7b`.
- Rebuilt and smoke-started `dist\StorytellerAssistant\StorytellerAssistant.exe`.
- Added an immediate theme selector with Light, Dark, and Sepia presets and
  a persisted application preference.

## 2026-12-06

- Added Review Mode with story-day navigation, read-only scene text, and
  current timeline warnings.
- Added autosaved, separate Markdown review notes under
  `.storyteller/review-notes`, isolated from scene prose and the disposable
  SQLite cache.
- Added conflict checks for review-note edits and tests for note persistence,
  safety, scene ordering, warnings, and non-mutation of scene content.
- Updated the product requirements, project vision, roadmap, architecture,
  and README for Phase 4 Review Mode.
- Rebuilt and smoke-started the Windows EXE with Review Mode included.

## 2026-12-06

- Added a Close Project control that saves pending edits, stops project
  monitoring, and clears project-specific UI state without exiting the app.
- Added UI coverage for closing and reopening a project while preserving scene
  content and separate review notes.
- Updated the product requirements, architecture, and README.
- Rebuilt and smoke-started the current Windows EXE with Close Project.

## 2026-12-06

- Added a Recent Projects selector that remembers up to ten available project
  folders in local application settings and opens them without browsing.
- Added UI tests for persistence, ordering, and reopening recent projects.
- Updated the product requirements, architecture, and README.
- Rebuilt the EXE with Recent Projects; Windows Application Control blocked
  smoke testing, so the policy was not bypassed.

## 2026-12-06

- Added Voice Capture with microphone recording, optional local Vosk
  transcription, editable transcript review, and explicit save/discard controls.
- Stored saved WAV files under the project's Assets/Voice Notes folder and
  created linked Inbox Markdown notes without changing story scenes.
- Protected pending recordings during project switching and application close;
  persisted the locally selected model folder without downloading or uploading
  audio.
- Added synthetic-audio tests for transcription behavior, invalid audio/model
  errors, project storage, and project-dependent UI controls.
- Updated the product requirements, project vision, roadmap, architecture, and
  README. Installed the optional voice extra for local validation; no model was
  downloaded and no EXE was built.

## 2026-12-06

- Preserved editor selection and dirty state during project-tree refreshes so
  saving a voice note cannot discard or spuriously dirty current scene edits.
- Added regression coverage for saving a voice note beside unsaved writing and
  for project-close behavior.

## 2026-12-06

- Fixed microphone startup checks to compare PySide audio error enum values,
  avoiding a false failure when Qt reports `NoError`.
- Added a regression test and verified the UI microphone start/stop path with a
  short temporary capture, which was discarded after validation.

## 2026-12-06

- Added an offline, searchable Reference Wiki available without an open
  project, with topic filters and read-only article details.
- Migrated selected genre, genre-convention, character-archetype, and
  story-archetype references from the legacy SQLite collection into a
  normalized catalog; omitted planning worksheets, quotes, named-work examples,
  and tables with unattributed or third-party source text.
- Added original starter references for magic-system design, character arcs,
  and writing techniques, with separate content attribution and licensing.
- Added a reusable legacy import script, package/build data inclusion, and
  focused import, catalog, search, and UI tests.
- Updated the on-demand Windows EXE task to bundle the Wiki's JSON and license
  files; no EXE was built.
- Updated the product requirements, project vision, roadmap, architecture, and
  README.

## 2026-12-06

- Unified the application and bundled Wiki catalog under the repository's
  existing CC0 license at the author's request.
- Removed the separate Wiki-content license notice and clarified that user
  project files are not covered by the application license.

## 2026-12-06

- Replaced the repository's CC0 license with GNU Affero General Public License
  version 3.0 (AGPL-3.0) for the application source and bundled Wiki catalog.
- Updated package metadata and current licensing documentation; clarified that
  user project files and third-party dependencies retain their own terms.

## 2026-12-06

- Updated the optional Windows EXE build task to include the AGPL license text
  in its output and clarified source-availability expectations for binary
  distribution. No EXE was built.

## 2026-12-06

- Reorganized Wiki browsing into expandable topic and section folders, including
  Character Arcs, Fantasy Characters, and Plot Arc Types.
- Preserved offline search across folder names, titles, and descriptions and
  updated the UI test and user documentation.

## 2026-12-06

- Added compact Project and Help menus, moving project actions and recent
  projects out of the main toolbar while keeping the theme selector visible.
- Added accessible How to Use and About dialogs and updated menu behavior tests
  and usage documentation.

## 2026-12-06

- Increased the Theme selector and popup option font size and minimum dimensions
  for readability; added UI assertions and updated the user documentation.

## 2026-12-06

- Added the supplied placeholder logo as the application icon and displayed it
  in the About dialog.
- Included the logo in package data and the optional Windows EXE task; documented
  how to replace it with final artist-created artwork.

## 2026-12-06

- Replaced the generic Light and Dark palettes with the Storyteller navy,
  antique-gold, and literary-paper theme; Dark is now the default while Sepia
  remains available.
- Added native Qt control/editor styling, visible gold focus and translucent
  selection states, and a readable serif for the main writing editor.
- Added CSS design tokens, button/card/input/editor examples, and a Tailwind
  theme configuration for future web views or prototypes.
- Documented measured WCAG contrast ratios and accessible text/focus variants;
  expanded UI tests for dark-first defaults, palette values, and theme switching.

## 2026-12-06

- Started the native Android companion under `mobile/android` with Android's
  system folder picker, persisted project access, Markdown browsing, and
  read-only file previews.
- Added creation of new Inbox Markdown notes using the desktop frontmatter
  format, plus focused formatter tests; existing project documents remain
  untouched.
- Documented Android Studio setup, debug APK sideloading, provider-managed
  sync, and updated the mobile requirements, architecture, roadmap, and README.
- Hardened the Android build with API 37 targeting, launcher and backup
  resources, and system-bar inset handling for edge-to-edge layouts.

## 2026-12-07 — Work paused

- Paused at the user's request to reduce memory use; the active Gradle process
  and API 37 emulator were stopped.
- A full clean validation had passed before the final unused-import/state
  cleanup. The latest incremental run completed unit tests and APK assembly
  but was stopped while lint was still running. Resume with
  `testDebugUnitTest assembleDebug lintDebug` from the temporary validation
  copy and confirm the final lint result.
- The final APK has not been installed or smoke-tested on the API 37 emulator.
  If resources allow, verify launch, persisted folder access, browsing, and
  Inbox note creation; then copy the verified APK to a user-accessible path.
- Finish with `git diff --check` and inspect the worktree, preserving the
  unrelated `storyteller/ui/main_window.py` change. Keep this history
  append-only.

## 2026-12-07

- Added deterministic scene and manuscript text statistics for word, character,
  paragraph, sentence, average length, common-word, and reading-time metrics.
- Added a project target word count stored in `storyteller.json`, with
  completion percentage and remaining-word display.
- Added live Scene and Manuscript statistics in the desktop UI and selectable
  serif, sans-serif, and readability-focused editor fonts and font sizes.
- Added Markdown and plain-text import plus DOCX, Markdown, and plain-text
  selected-item and manuscript export.
- Added manuscript title, copyright, and dedication project settings and
  DOCX/Markdown front pages.
- Added Storyteller scene assembly in story-day order with stable manual
  sort-order and title fallbacks.
- Added statistics, import/export, project-target, and sample Markdown tests.
- Updated README, roadmap, architecture, and product requirements.
- Installed `python-docx` through the project dependency manifest.
- Retried Android `testDebugUnitTest assembleDebug lintDebug` with the
  Android Studio JDK and SDK configured. Validation remains blocked by stale
  locked build-output directories that Gradle could not delete.

## 2026-12-07

- Restored valid Android Gradle environment variables for the Android Studio
  JDK and SDK and cleared the stale build lock by moving the prior build
  directory aside.
- Re-ran `testDebugUnitTest assembleDebug lintDebug` successfully. All unit
  tests, APK assembly, and lint checks passed.
- Installed Inno Setup 6 and added an Inno Setup installer project plus the
  **Storyteller: Build Windows Installer** VS Code task.
- Built and verified the Windows desktop executable and installer:
  `The-Storyteller-Assistant-Setup-0.2.0.exe`.
- Built and copied `Storyteller-Android-debug.apk` to the repository root.
- Started the API 37 emulator, installed the APK, launched the companion,
  confirmed the Project UI and restored-folder state, and verified the
  New Inbox note dialog.
- Smoke-started and stopped the packaged Windows desktop executable.

## 2026-12-07

- Added a guided starter-project workflow with Mara, Dawn Harbor, The Missing
  Lantern, and two linked sample scenes.
- Added timestamped project ZIP backups that include Markdown, assets,
  configuration, and review notes while excluding the disposable SQLite cache.
- Added validated backup restore with safety-snapshot creation and project
  reindexing.
- Added Project menu actions for starter creation, backup creation, and restore.
- Added starter-project and backup/restore engine tests, including invalid
  archive rejection and review-note preservation.
- Updated the README, architecture, product requirements, and roadmap for
  onboarding and recovery workflows.

## 2026-12-07

- Added an on-demand offline spelling check for selected Markdown item bodies.
- Added project dictionaries under `.storyteller/dictionary.txt` and personal
  dictionaries under the user's `.storyteller/dictionary.txt`.
- Added spelling suggestions, occurrence counts, and project/personal word
  addition controls.
- Added the `pyspellchecker` dependency and focused spelling tests.
- Updated the README, architecture, product requirements, and roadmap.

## 2026-12-07

- Rebuilt the Windows executable and Inno Setup installer with guided
  starter-project, backup/restore, and offline spelling support.
- Smoke-started the rebuilt desktop executable and confirmed that the main
  window remained running.

## 2026-12-07

- Added a manuscript preview dialog showing ordered front pages and scene
  assembly without modifying source Markdown.
- Added deterministic local StoryQL parsing and execution for entity type,
  metadata WHERE clauses, ordering, and limits.
- Added Project menu actions for manuscript preview and StoryQL queries.
- Added StoryQL tests for metadata filtering, ordering, limits, and invalid
  query handling.
- Updated roadmap, requirements, architecture, and README for completed
  publishing preview and StoryQL work.

## 2026-12-07

- Added provider-folder coauthoring support through optional author identity
  and `last_edited_by`/`last_edited_at` Markdown metadata.
- Added Project menu controls for author-name setup and collaboration status.
- Documented provider-managed synchronization and existing external-change
  conflict resolution in the product requirements, roadmap, architecture,
  and README.
- Kept collaboration local and provider-folder based; no proprietary
  collaboration server was introduced.

## 2026-12-07

- Completed the provider-folder collaboration implementation with author-name
  setup, collaboration status, and `last_edited_by`/`last_edited_at` metadata.
- Ran 75 passing desktop tests and rebuilt the Windows executable and Inno
  Setup installer with the final collaboration, StoryQL, publishing preview,
  starter-project, recovery, and spelling support.
- Reviewed the project roadmap and implementation markers after completion.
  No unchecked roadmap items or TODO/FIXME markers remain.

## 2026-12-07

- Added a full-application-window Focus Mode opened with F11 from the View
  menu or the main shortcut action.
- Reused the active story editor inside the focus surface so text, cursor,
  selection, dirty state, autosave, and external-change behavior remain shared
  with the normal editor.
- Added a blurred and adjustable-opacity background plus a compact bottom
  control bar for writing width, Focus Mode text size, left/center/right
  placement, and exit.
- Persisted Focus Mode presentation settings independently while restoring the
  normal editor font and layout position on exit or application close.
- Added focused UI tests for shared-editor behavior, settings, Escape/F11
  access, restoration, autosave state, and the no-selected-item guard.

## 2026-12-07

- Added platform-standard and Windows-familiar `QAction` shortcuts for project,
  item, folder, save, open, import/export, search, backup, restore, spelling,
  Focus Mode, Help, and enabled-tab navigation.
- Assigned Ctrl+N to New Item and Ctrl+Shift+N to New Folder so the common new
  shortcuts create writing content rather than a project.
- Added Alt-key mnemonics to Project, View, Help, and their commands.
- Added Help > Keyboard Shortcuts with the complete command reference and
  standard editor-control guidance.
- Added UI tests covering shortcut assignments, menu mnemonics, search focus,
  enabled-tab cycling, and the shortcut-reference content.

## 2026-12-07

- Fixed scene relationship dropdowns so clicking anywhere in the editable
  field opens the popup instead of requiring the small arrow.
- Preserved checked Character, Location, and Plotline selections while
  metadata options refresh during autosave and project reindexing.
- Corrected the editable display after Qt processes a checked-row click so all
  selected relationships remain visibly listed instead of only the last
  clicked item.
- Added component and integration tests for whole-field opening, multi-select
  display feedback, selection preservation, and explicit clearing.

## 2026-12-07

- Fixed Markdown entity classification for files in nested project folders.
  A file without an explicit `type` now inherits the configured top-level
  project folder type, so nested Locations files appear in the scene Location
  dropdown.
- Normalized explicit frontmatter `type` whitespace while preserving it over
  folder-based inference.
- Added engine and UI regression tests for nested location discovery,
  explicit-type precedence, and location dropdown population.

## 2026-12-07

- Fixed checkable relationship popup layout after discovering that a populated
  Location model rendered its visible list at 2 pixels high while the data row
  had an invalid rectangle.
- Added explicit row size hints and minimum/maximum popup sizing, and force a
  list-view layout pass when options change or the popup opens.
- Added a regression assertion that visible option rows are at least 30 pixels
  high; the affected real-project Location row now renders at 34 pixels high.

## 2026-12-07

- Changed whole-field relationship dropdown opening from mouse press to mouse
  release so Qt no longer closes a popup during the remainder of the same
  click.
- Added press/release regression coverage confirming the popup remains closed
  during press and stays open after the completed field click, while arrow-based
  popup behavior remains native.

## 2026-12-07

- Made the Character Dashboard tab available whenever the project contains
  character entities instead of disabling it unless a character file is the
  active editor item.
- Added an in-dashboard character selector, preserving synchronization when a
  character is opened from the project tree while allowing the dashboard to be
  used from a selected scene or other entity type.
- Added UI coverage that clicks the Character Dashboard tab while a scene is
  selected and verifies character switching.

## 2026-12-07

- Added deterministic Character Dashboard detection for exact, case-insensitive
  whole-name mentions in scene prose, labeled as "Mentioned in text".
- Kept prose detection read-only: it derives dashboard appearances without
  adding or rewriting scene character metadata.
- Prevented partial-name false positives, including names embedded in longer
  words or hyphenated names.
- Added dashboard tests and verified the current project now lists Ana in the
  scene where her name appears in the manuscript text.

## 2026-12-07

- Replaced the technical standalone Context Builder tab with an integrated,
  guided AI Analysis workflow.
- Added plain-language review and scope preset buttons, a visible three-step
  structure, larger consent control, clearer status cards, and a simplified
  Run local review action.
- Added Check Ollama Setup to list models already installed on the computer,
  select an available model, and prevent known-missing models from running.
- Replaced raw Ollama HTTP/JSON failures with actionable model-install,
  service-start, and retry guidance.
- Added provider and UI tests for model discovery, missing-model messages,
  preset selection, setup recovery, and approval behavior.

## 2026-12-07

- Strengthened AI Analysis approval as an explicit action: the card now starts
  with "ACTION REQUIRED" and the checkbox begins with "CHECK THIS BOX".
- Added a high-contrast approval card and larger bordered checkbox indicator
  using warning, surface, text, and focus colors from every built-in theme.
- Changed the approval text and instruction to "APPROVED" and "APPROVAL
  COMPLETE" after selection so the state remains clear even before the local
  review runs.

## 2026-12-07

- Rebuilt AI Analysis from the ground up as a non-technical Story Coach tab.
- Replaced setup terminology, preview tabs, and a separate consent checkbox with
  four review cards and one Start Review action.
- Moved the exact-text privacy review into one Start Local Review confirmation
  dialog so the main screen remains simple for non-technical users.
- Added a branded Windows ICO generated from the packaged logo and embedded it
  in the PyInstaller executable, installer, package data, and shortcut icon
  metadata; Windows app identity is also registered at launch.

## 2026-12-07

- Kept Start Review actionable when setup or item selection is incomplete,
  showing a specific status message instead of appearing disabled or inert.
- Added an independent item selector to Relationship Explorer and enabled the
  tab whenever a project contains indexed items.
- Added UI regression tests for no-selection Start Review guidance and opening
  Relationship Explorer without an active editor item.
- Documented that VS Code launches use `python.exe` and may retain Python's
  taskbar icon; the packaged Windows executable embeds the branded icon.

## 2026-12-07

- Added a graphical, metadata-driven Timeline canvas while retaining the
  original detailed table.
- Rendered scene cards with story day, title, POV, character/location counts,
  warning states, connector markers, and gap callouts.
- Added Visual Timeline/Table controls and click-to-open behavior in both views.
- Kept both views synchronized from the same deterministic timeline report and
  refreshed graphic colors when the application theme changes.

## 2026-12-07

- Added a public GitHub Pages download site with separate Windows and Android
  downloads, an isolated beta section, release information, and feedback.
- Added tag-driven GitHub Release automation for Windows installers, signed
  Android APKs, and SHA-256 checksums.
- Added desktop manual and daily update checks with Stable and Beta channels,
  integrity verification, explicit installation consent, and installer launch.
- Added an in-app Feedback action backed by a privacy-conscious GitHub issue
  form rather than collecting email or story content in the application.
- Synchronized public desktop and Android fallback versions at 0.2.0 and added
  persistent Android release-key configuration.
- Added release, signing, beta-testing, GitHub Pages, and owner-only repository
  configuration documentation.

## 2026-12-07

- Ran the full desktop regression suite: Python compilation, 99 automated
  tests, and workspace diagnostics completed without errors.
- Built and smoke-tested a fresh PyInstaller Windows executable and built the
  Inno Setup installer successfully.
- Built the Android debug APK and ran its unit-test task with the locally
  installed Android Studio JDK and SDK.
- Verified the Storyteller Ollama setup call reaches the loopback service and
  discovers the installed `qwen2.5:7b` model without sending project content.
- Verified the static download site renders locally and identified the missing
  GitHub Pages enablement as the cause of the failed deployment.
- Updated the Pages workflow to enable the site on deployment and aligned the
  release documentation with that behavior.

## 2026-12-08

- Replaced hard-coded latest-release download URLs with safe Release-page
  fallbacks so the public site never sends users to a 404 before a stable
  release exists.
- Added exact stable-asset resolution after the GitHub Release API responds and
  retained release browsing when the API is unavailable or assets are missing.
- Added regression coverage preventing direct latest-download links from
  returning before a matching published asset has been verified.

## 2026-12-08

- Marked the checked-in Android Gradle wrapper executable so the Linux Release
  workflow can build and sign the APK after the `v0.2.0` tag is published.

## 2026-12-09

- Fixed single-item project navigator selections so loading an entity no longer
  clears the title and body editor through the multi-select handler.
- Added a UI regression assertion confirming that selected scene text remains
  visible after navigator selection.

## 2026-12-09

- Added Windows-style Ctrl+Shift+click range selection for project navigator
  entities, preserving earlier Ctrl-selected items while adding the range.
- Added a multiselect regression test for Ctrl+Shift range selection.

## 2026-12-09

- Added Ctrl+click, Shift+click, and Ctrl+Shift+click project selection
  instructions to the Keyboard Shortcuts help dialog.
- Added a top-toolbar "Update Available" action that appears after automatic
  update discovery and opens the existing update confirmation flow.

## 2026-12-09

- Added debounced live spelling highlights to the main writing editor using
  red spell-check underlines.
- Live spelling respects project and personal dictionaries and clears when
  the editor is cleared or the project closes.

## 2026-12-09

- Changed new-folder creation to always place folders at the project root.
- Added folder and file context menus for rename and move operations.
- Added folder/file hierarchy movement through drag-and-drop, Ctrl+Left,
  Ctrl+Right, and documented these controls in Keyboard Shortcuts help.

## 2026-12-09

- Expanded project right-click menus with Copy and confirmed Delete actions.
- Added collision-safe copying and project-safe deletion for folders and files.

## 2026-12-09

- Added external drag-and-drop media import to the project navigator and Media
  tab.
- Added individual media entries to the project navigator and an in-app image
  preview pane.
- Made the Media tab Import action visually distinct from filter and secondary
  controls.

## 2026-12-09

- Expanded automatic media recognition for existing project PNG, JPG, JPEG,
  GIF, WEBP, BMP, SVG, TIFF, audio, video, and document files.
- Added a one-at-a-time in-app image viewer with Previous/Next controls,
  project image position, and Left/Right keyboard navigation.

## 2026-12-09

- Added decimal story-day support alongside whole-number story days.
- Added optional scene order and time-of-day metadata for scenes.
- Updated timeline, table, and manuscript ordering to use story day, time,
  scene order, and existing manual order fallbacks.

## 2026-12-09

- Moved live spelling analysis off the Qt UI thread and added a bounded,
  cached spelling scan to prevent scene selection from freezing.
- Added stale-result protection and ignored live highlighting for files over
  100,000 characters.

## 2026-12-09

- Prepared release 0.3.2 with project text loading fixes, Windows-style
  Ctrl+Shift range selection, the top-toolbar update notification, and live
  spelling highlights.

## 2026-12-09

- Removed the Run StoryQL action from the Project menu.

## 2026-12-09

- Updated the public download page to use direct latest-release APK and
  Windows installer URLs and added download-start status feedback.

- Cache-busted the public download script so browsers load the corrected
  download behavior immediately.

## 2026-12-09

- Prepared release 0.3.3 with project hierarchy controls, confirmed
  right-click Copy/Rename/Delete actions, live spelling performance fixes,
  decimal story days, scene order and time metadata, in-app media preview,
  direct public download links, and removal of the unused StoryQL menu action.
# 2026-12-19

- Aligned the Python package metadata and Inno Setup fallback version with the
  v0.3.7 application version so release packaging reports the correct version.
- Confirmed the public download page and desktop updater both read GitHub
  Releases dynamically; v0.3.7 will appear after its failed Release workflow
  can publish the Windows installer and checksum assets.

## 2026-12-19

- Made Windows Authenticode signing optional so release builds can publish
  unsigned installers when no certificate is configured.
- Added manual release workflow dispatch for rebuilding an existing tag after
  a failed release, and documented the unsigned installer warning.

## 2026-12-19

- Added a simple privacy page describing local project storage and the
  optional GitHub, Ollama, and feedback connections.
- Linked the privacy page from the landing page and footer.

## 2026-12-19

- Reduced the full-window blur radius used by Focus Mode to make opening the
  writing overlay less expensive.
- Preserved the active text cursor and selection while moving the shared
  editor into and out of the Focus Mode overlay.
- Preserved the text cursor and selection after autosave refreshes and reloads
  the currently edited document.
- Removed the full project reindex and UI refresh from routine autosaves so
  typing can resume immediately after a pause.
- Added a bulk save of all indexed project Markdown entities when closing a
  project or exiting the application, followed by one index refresh.
- Debounced live active-scene statistics and stopped recalculating full
  manuscript statistics synchronously on every editor keystroke.
- Removed automatic statistics updates during typing; statistics now refresh
  on saves and when the Statistics tab is opened.
- Prevented routine autosaves from reindexing the project and removed
  automatic live spelling scans/highlight rebuilds from the typing path.
- Replaced full-file reads in editor and review-note change checks with
  modification-time and size checks to keep autosave checks lightweight.
- Stopped starting automatic spelling scans when loading a scene; spelling
  remains available through the explicit check and suggestion actions.
- Suppressed project-watcher refreshes caused by the app's own Markdown saves,
  avoiding a second project reindex immediately after autosave.

## 2026-12-19

- Prepared stable release v0.3.8 with the Focus Mode cursor and typing
  responsiveness fixes, bulk close save, and matching version metadata.
- Added user-facing v0.3.8 release notes; the landing page and desktop updater
  resolve stable releases and their download assets through GitHub Releases.
