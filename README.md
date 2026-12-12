# The Storyteller Assistant

The Storyteller Assistant is an offline-first desktop writing system that keeps
your novel in ordinary Markdown files. It is built to organize stories, not
write them.

## Download

- **Project website:** [darrellwolfe.github.io/The-Storyteller-Assistant](https://darrellwolfe.github.io/The-Storyteller-Assistant/)
- **Windows:** Download and run the standard installer from the project
  website.
- **Android:** Download the APK from the project website. Android may ask for
  permission to install from the browser or downloaded-file provider.
- **Beta testing:** The website shows preview downloads when a tagged
  alpha/beta Release exists. In the desktop app, choose
  **Help > Update Channel** and select **Beta** to receive preview updates.
- **Verification:** Every GitHub Release includes `SHA256SUMS.txt`.

Only clone and build the source if you want to inspect or improve the project.
The normal installer does not require Python or administrator access.

## Requirements

- Windows 10 or later
- Python 3.10 or later

## Install

From a terminal in the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

Alternatively, run `python install_dependencies.py` to install the app and its
runtime dependencies from `pyproject.toml`. Add `--test` to include test tools,
or `--voice` to include offline transcription support.

Voice Capture can record and save audio without additional packages. To enable
offline transcription, install the optional dependency:

```powershell
python -m pip install -e ".[voice]"
```

The app does not download speech models. Obtain and unpack a Vosk model
separately, then choose its folder in the **Voice Capture** tab.

## Start the application

```powershell
storyteller
```

You can also run:

```powershell
python -m storyteller.app.main
```

From the repository root, `python run.py` starts the same application. In VS
Code, open `run.py` and select **Run Python File**.

### Launch from VS Code

Open the repository, then press **F5** and choose
**Storyteller: Run Application**. You can also use **Terminal > Run Task** and
select **Storyteller: Launch Application**.

The launch configuration uses VS Code's selected Python interpreter. Select
the repository `.venv` interpreter if VS Code is not using it.

Use the compact menu bar at the top for project actions: **Project** contains
Create/Open, Recent Projects, Close Project, New Folder, and New Item. **Help**
contains **How to Use** and **About**. The **Theme** selector remains visible
in the top toolbar.
The About dialog displays the current placeholder logo from
`storyteller\assets\TheStorytellerAssistant_Logo.png`; replace that asset with
the final artist-created version when it is ready.

### Build a Windows EXE

Install the optional build dependency once:

```powershell
python -m pip install -e ".[build]"
```

To create a new EXE when needed:

1. Press **Ctrl+Shift+B** and choose **Storyteller: Build Windows EXE**, or
   open **Terminal > Run Task**.
2. The EXE is written under
   `dist\build_<timestamp>\StorytellerAssistant\StorytellerAssistant.exe`.
   Each build gets a fresh output folder so a previous build synced by OneDrive
   cannot block the next build.

Run the build task only when you want a new distributable. Normal launches
and tests do not rebuild the EXE.

### Build a Windows installer

Install **Inno Setup 6** once, then press **Ctrl+Shift+B** and choose
**Storyteller: Build Windows Installer**. The task builds the PyInstaller
application and creates:

```text
dist\installer\The-Storyteller-Assistant-Setup-0.2.0.exe
```

The installer creates Start Menu and optional desktop shortcuts and supports
normal Add/Remove Programs uninstall behavior.

The packaged EXE and installer use the branded Windows icon. When launching the
source through VS Code/Python, Windows may show Python's taskbar icon because
the host process is `python.exe`; use the packaged executable to verify the
branded taskbar icon.

### Android companion

The Android MVP is a separate native app in [`mobile\android`](./mobile/android).
Open that folder in Android Studio, let Gradle sync, then run it on an emulator
or connected phone. It lets you choose a project folder, browse Markdown
read-only, and create new notes in `Inbox`.

To install without the Play Store, build a debug APK in Android Studio using
**Build > Build App Bundle(s) / APK(s) > Build APK(s)**. The APK appears at
`mobile\android\app\build\outputs\apk\debug\app-debug.apk`; transfer it to your
phone and approve the Android prompt to install from that source. This debug
APK is for personal testing. See [`mobile\android\README.md`](./mobile/android/README.md)
for details.

The app does not implement cloud syncing. It relies on the storage provider
chosen in Android's folder picker; sync, offline availability, and write
support depend on that provider. Avoid editing the same file on desktop and
phone simultaneously.

### Automatic updates

Windows installations built from the release installer check GitHub Releases
the first time they start and every 90 days after that. Select
**Help > Check for Updates** to check immediately, or
**Help > Update Channel** to choose Stable or Beta releases.

Storyteller downloads the Windows installer and checksum from the configured
GitHub repository, verifies its SHA-256 value, asks for permission, closes
safely, and launches the normal installer. It does not send project content as
part of an update check.

The Android companion is installed separately from the website or its APK.
Android package upgrades require every release to use the same private upload
key.

### Feedback and privacy

Choose **Help > Send Feedback** to open the repository's GitHub feedback form.
GitHub sign-in is required for submission. The app does not send feedback,
project files, story text, or logs automatically. Do not paste private writing
or credentials into a feedback issue.

### Folder coauthoring

Choose **Project > Set Author Name** to identify saved edits. Storyteller writes
`last_edited_by` and `last_edited_at` fields into Markdown frontmatter. Use a
folder provider such as OneDrive or Dropbox for provider-managed synchronization.
If another editor changes a Markdown file while it is open, Storyteller offers
reload, overwrite, or keep-editing choices before the app applies a save.

## Create or open a project

1. Choose **Project > Create Project** and select a folder name.
2. The application creates standard story folders and a `storyteller.json`
   project file.
3. Choose **Project > New Item**, select **scene**, and enter a title.
4. Choose **Project > Open Project** later to return to the same folder.
5. Choose **Project > Close Project** to close the current folder and clear
   the workspace without exiting the application. Pending editor changes and
   review notes are saved before the project closes.
6. Use **Project > Recent Projects** to reopen one of the ten most recent
   project folders. The app remembers project paths in your local settings,
   skips folders that are no longer available, and does not store story content
   in this list.

To learn the workflow faster, choose **Project > Create Starter Project**.
The starter includes a character, location, plotline, and two sample scenes.
Open the Character Dashboard, Timeline, and editor tabs to explore the example.

Your writing is stored in Markdown under folders such as `Scenes`,
`Characters`, `Locations`, `Plotlines`, `Research`, `Assets`, and `Inbox`.

The SQLite cache in `.storyteller/cache.sqlite3` is disposable. The Markdown
files and `storyteller.json` remain the source of truth.
Review notes under `.storyteller/review-notes` are user data, not cache; they
are retained across reindexing and travel with the project folder.

## Editing

- Use the **Theme** selector in the top toolbar to switch among **Dark**,
  **Light**, and **Sepia**. Dark is selected on first launch; your choice is
  remembered between launches.
- Use **View > Editor Font** to choose Georgia serif, Segoe UI sans serif,
  or Verdana readability styling. Use **View > Editor Font Size** to select
  a writing font size from 12 to 20 points.
- Press **F11** or choose **View > Focus Mode** to concentrate on the selected
  item. The normal interface is blurred and dimmed behind the writing area.
  Use the bottom controls to adjust writing width, Focus Mode text size,
  left/center/right placement, and background opacity. Press **F11** or
  **Escape** to return. These Focus Mode preferences are remembered
  separately from the normal editor font settings.
- Use keyboard controls throughout the workspace: **Ctrl+N** creates a new
  item, **Ctrl+Shift+N** creates a folder, **Ctrl+O** opens a project,
  **Ctrl+S** saves, **Ctrl+F** focuses project search, **F7** checks spelling,
  and **Ctrl+PgUp/Ctrl+PgDown** changes enabled editor tabs. Use **Alt+P**,
  **Alt+V**, and **Alt+H** to open the Project, View, and Help menus. Open
  **Help > Keyboard Shortcuts** for the complete list.
- Use **View > Check Spelling** to scan the selected item offline. Custom words
  can be added to a project dictionary or the personal dictionary stored under
  your user profile. Spelling data never leaves the computer.
- Open the **Statistics** tab for live scene and manuscript counts. Scene
  statistics cover the selected scene; manuscript statistics include all
  Scene documents and update after writing or project changes.
- Set a project target in **Statistics**. The target is stored in
  `storyteller.json`, and the manuscript panel shows remaining words and
  completion percentage.
- The color palette, contrast guidance, CSS variables, and component examples
  are documented in [`design/theme-guide.md`](./design/theme-guide.md). The
  companion Tailwind config is for future web views or prototypes; the current
  application is styled natively with PySide6.
- Use the left-hand **Project** tree to browse folders and files. Search filters
  the tree.
- Edit title, type, status, point of view, story day, characters, locations,
  and plotlines in the inspector.
- Write in the Markdown editor.
- Choose **Save** to update the Markdown file.
- Editing automatically saves after you stop typing for a short pause.
  The status area confirms **Saved**, **Unsaved**, or save conflicts.
- If a Markdown file changes outside the application, a clean editor reloads
  it automatically. If you have unsaved app edits, the application asks whether
  to reload, overwrite, or keep editing.
- Changes made in VS Code or another editor are detected and reindexed
  automatically.
- Use **Project > New Folder** to create a logical folder under the project or
  the currently selected folder.
- Use **Project > New Item** to create a scene, character, location, plotline,
  research item, or inbox note. The item is placed in its matching project
  folder.
- The editor adapts to the selected type: scenes show story metadata,
  characters show profile fields and biography, and other items show relevant
  description and notes fields.
- Change an item's type in the inspector to reclassify it into the matching
  folder.
- Choose POV from the character dropdown. Select characters, locations, and
  plotlines from their multi-select dropdowns; create an entity first for it to
  appear as a relationship choice.
- Character items have editable description and biography fields. Open the
  **Character Dashboard** tab at any time and choose a character to see
  calculated scene appearances, locations, and plotlines; double-click an
  appearance to open that scene. Appearances include explicit POV/character
  metadata and exact, case-insensitive whole-name mentions in scene prose.
- Select any item and open the **Relationship Explorer** tab to see its direct
  links to characters, scenes, locations, and plotlines. The tab is available
  whenever a project is open; choose any item from its selector even when no
  item is active in the editor. Double-click a linked item to navigate to it.
- Use **Review Mode** to move through scenes in story-day order, read each
  scene without editing it, and see its current timeline warnings. Write
  separate review notes; they autosave to Markdown sidecars under
  `.storyteller\review-notes` and never alter the scene document.
- Use **Voice Capture** to record a microphone note, transcribe it locally
  with your selected Vosk model, and review or edit the transcript before
  saving. The app keeps the WAV under `Assets\Voice Notes` and creates a linked
  Markdown note in `Inbox`. You can save the recording without transcription.
  Recordings are never uploaded; pending recordings prompt you to save, discard,
  or cancel before project switching or app closure.
- Use **Story Wiki** to browse and edit project-based character, location, scene,
  plotline, magic system, research, and note pages.
- Use **Writer Reference** even when no project is open to browse the offline reference
  library. Browse expandable topic folders such as **Character Arcs**,
  **Fantasy Characters**, and **Plot Arc Types**, or search across folder names,
  article titles, and descriptions. Articles are read-only background
  information; they do not populate or modify your project.
- Drag a Markdown file onto a folder to move it. Drag it above or below another
  Markdown file in the same folder to change its order. Manual order is saved
  in the Markdown frontmatter as `sort_order`.
- Other project files, such as assets, are visible and can be moved into
  folders. The project configuration and internal cache are kept out of the
  navigator.

## Backups and recovery

- Choose **Project > Create Backup** and select a destination. The app creates
  a timestamped ZIP containing project Markdown, assets, project configuration,
  and review notes. The disposable SQLite cache is excluded.
- Choose **Project > Restore from Backup** and select a ZIP. The app validates
  the archive, creates a safety backup of the current project, and restores
  the archived project files. The restore never imports cache database files.
- Backups are not a replacement for normal copies or provider-based
  synchronization. Keep important projects in a separately backed-up folder.

## Import and manuscript export

- Choose **Project > Import File** to copy a Markdown or plain-text file into
  the project as a scene or another selected entity type.
- Choose **Project > Export Current Item** to export the selected item as
  DOCX, Markdown, or plain text.
- Choose **Project > Manuscript Details** to set the manuscript title,
  copyright text, and dedication stored in `storyteller.json`.
- Choose **Project > Create Manuscript** to assemble the project's scenes into
  one Markdown, plain-text, or DOCX manuscript. Scene titles, title page,
  copyright, and dedication are arranged as front matter; scene bodies remain
  unchanged in the project.
- Choose **Project > Preview Manuscript** to review the assembled scene order
  and front pages before exporting.
- Choose **Project > Run StoryQL** to query indexed entities locally. Example:
  `SELECT scenes WHERE character = Mara AND status = draft ORDER BY story_day ASC LIMIT 20`.

Manuscript scene order follows each scene's valid story day, then manual
`sort_order`, then title and path. Only entity type `scene` or `scenes`
contributes to manuscript statistics and assembly.

## Timeline

Choose the **Timeline** tab in the project navigator to view scenes in
story-day order. Use **Visual Timeline** for a horizontal graphical canvas with
scene cards, story-day markers, warnings, and gap callouts, or choose **Table**
for the full metadata columns. Click a card or table row to load that scene in
the editor. Scenes without a
valid positive whole-number `story_day` appear after numbered scenes. The
timeline flags missing or invalid days and missing POV, character, and
location metadata, unresolved POV/character/location/plotline references, and
reports gaps between assigned story days. References are matched
case-insensitively against project entities. Multiple scenes on the same day
are supported.

The timeline is currently read-only: it does not reorder scenes or modify
Markdown files. Update scene metadata in the editor and save to change the
timeline.

## Markdown format

The application writes YAML frontmatter followed by plain Markdown:

```md
---
type: scene
title: Arrival
pov: Sarah
characters:
  - Sarah
  - David
locations:
  - Spokane
plotlines:
  - Missing Artifact
story_day: 14
status: draft
---

Sarah stepped from the train...
```

You may edit these files outside the application. The application rebuilds
its index and relationships from the files.

## Run tests

```powershell
python -m pytest
```

Application logs are stored in `%USERPROFILE%\.storyteller\logs` and rotate
automatically. Settings such as the Ollama model are stored in
`%USERPROFILE%\.storyteller\settings.json`.
The selected local Vosk model folder is also stored in these user settings.
The application source code and bundled Wiki catalog are licensed under the
GNU Affero General Public License v3.0 (AGPL-3.0); see `LICENSE`. Copyright
remains with the project contributors; the license grants reuse rights but
does not transfer ownership. You may redistribute the app, including for a
fee, under the license terms. If you distribute a build in binary form, you
must make its corresponding source available under AGPL-3.0. If a modified
version supports remote network interaction, the license also requires
offering its corresponding source to those users. The optional EXE build task
includes the license text. Third-party dependencies retain their own licenses,
and your story and project files remain yours and are not relicensed by the app.

## AI policy

AI is optional. The **Story Coach** tab provides a guided local review through
Ollama. Choose a plain-language review such as **Quick Check**,
**Character Review**, **Plot Thread Review**, or **Full Story Review**. AI may offer
evidence-based observations and questions, but it does not write, rewrite, or
suggest replacement story prose. Results are advisory and never saved to
Markdown files.

To enable analysis:

1. Install Ollama separately and download a model, for example
   `ollama pull llama3.2`.
2. Start Ollama locally and use a locally downloaded, non-cloud model. The
   application itself connects only to `127.0.0.1:11434`; it does not contact
   cloud AI providers. Ollama's own configuration is managed separately.
3. Open **Story Coach** and choose a review card: Quick Check, Character
   Review, Plot Thread Review, or Full Story Review.
4. Select **Check Ollama Setup**. Storyteller lists models already installed on
   this computer and selects an available model. Nothing from the project is
   sent during this setup check.
5. Select **Start Review**. If the selected review needs an editor item, the
   app tells you exactly what to select instead of leaving the button inert. A
   single confirmation window shows the exact text
   and explains that it stays on this computer. Select **Start Local Review**
   there to begin.

No analysis request occurs automatically. The application does not send
project content until you have previewed it, checked the approval box, and
started the review. Save Markdown changes before preparing the preview.
Whole-project context is limited to 100,000 characters; use the selected-item
scope for larger projects.
Live Ollama support was validated with a local `qwen2.5:7b` model. Analysis
behavior depends on the quality of the selected local model and remains
advisory.
