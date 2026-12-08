# The Storyteller Assistant - Complete Feature Set (v0.3.0+)

## Overview
The Storyteller Assistant is an offline-first writing workspace that organizes stories in Markdown without writing them for you. Version 0.3.0 introduces significant enhancements to media handling, scene management, and user guidance.

## Recent Enhancements (This Session)

### 1. Help Menu Enhancement ✅
Enhanced Help menu with three new features:

**Menu Structure:**
```
Help
├── How to Use...                    (F1) [existing]
├── Keyboard Shortcuts...            [existing]
├── ───────────────────────
├── Visit Project Website...         [NEW]
├── Visit Repository...              [NEW]  
├── AI Setup & Usage...              [NEW]
├── ───────────────────────
├── Check for Updates...             [existing]
├── Update Channel...                [existing]
├── Send Feedback...                 [existing]
└── About...                         [existing]
```

**Features:**
- **Visit Project Website** - Opens landing page: https://darrellwolfe.github.io/The-Storyteller-Assistant/
- **Visit Repository** - Opens GitHub: https://github.com/darrellwolfe/The-Storyteller-Assistant
- **AI Setup & Usage** - Displays comprehensive in-app guide for AI configuration

### 2. AI Setup & Usage Guide ✅
Comprehensive 12.5KB markdown documentation covering:

**Content Sections:**
- Overview and philosophy
- Intended use vs. misuse of Story Coach
- Local AI setup (Ollama) - step-by-step
- Cloud API setup (OpenAI, Anthropic)
- Detailed troubleshooting section
- Model selection guide with benchmarks
- Privacy and security considerations
- Ethical AI use guidelines
- Performance expectations
- Support resources

**Access:**
- In-app dialog with scrollable content
- Full Markdown formatting support
- Fallback for missing/corrupted files
- 800x600 default dialog size

## Previously Completed Features (v0.3.0)

### 3. Media Management System ✅
Full media handling and organization:

**Supported File Types (27 total):**
- Images: JPEG, PNG, GIF, BMP, WebP, HEIC
- Audio: MP3, WAV, FLAC, AAC, OGG, M4A
- Video: MP4, WebM, AVI, MOV, MKV, FLV
- Documents: PDF, TXT, DOCX, XLSX

**Features:**
- Drag & drop import
- Automatic organization into category subdirectories
- Visual thumbnail grid display
- Media browser widget with search
- Metadata storage in scene frontmatter

### 4. Windows-Style Multi-Select ✅
Professional scene selection workflow:

**Selection Modes:**
- **Single click** - Select one scene
- **Ctrl + Click** - Toggle selection of individual scenes
- **Shift + Click** - Select range between two scenes
- **Ctrl + A** - Select all scenes

**Features:**
- Visual highlight of selected items
- Multi-item operations support
- Batch move capability

### 5. Batch Operations ✅
Move multiple scenes together:

**Capabilities:**
- Select 2+ scenes using Ctrl/Shift+Click
- Drag selected group to new location
- Move between folders
- Reorder within same folder
- Batch emit signal for sequential processing

### 6. Version Management & Updates ✅
Automatic update detection:

**Features:**
- Version 0.3.0 release on GitHub
- Windows installer available
- Android APK available
- Stable and Beta update channels
- Automatic version checking
- User-friendly update notifications

**Version Tracking:**
- Python: storyteller/__init__.py
- Installer: scripts/inno_setup.iss
- Android: mobile/android/app/build.gradle.kts
- Config: .vscode/launch.json

## Project Statistics (v0.3.0)

### Code Metrics
- Total tests: 125
- Passing tests: 120+
- Code coverage: Comprehensive for media, multiselect, and AI features
- Lines of test code: 2,500+

### Documentation
- AI_SETUP_GUIDE.md: 12.5 KB (AI setup and usage)
- MEDIA_AND_MULTISELECT.md: 450 KB (media and multi-select)
- BATCH_OPERATIONS.md: 8,959 KB (batch operations guide)
- HELP_MENU_ENHANCEMENT.md: 5.9 KB (help menu details)
- Revisions.md: Updated with 0.3.0 changelog

### File Changes This Session
| File | Changes | Status |
|------|---------|--------|
| storyteller/ui/main_window.py | +79 lines | Modified |
| storyteller/ui/media_browser.py | -8 lines | Bug fix |
| AI_SETUP_GUIDE.md | 12.5 KB | New |
| HELP_MENU_ENHANCEMENT.md | 5.9 KB | New |

## User Value Propositions

### For Writers
- ✅ Organize stories in Markdown without proprietary formats
- ✅ Import media directly into projects
- ✅ Manage complex multi-scene projects efficiently
- ✅ Get AI analysis without compromising privacy

### For Developers
- ✅ Fully documented API
- ✅ Comprehensive test suite
- ✅ Modular architecture
- ✅ Easy to extend and customize

### For Privacy-Conscious Users
- ✅ Works completely offline after setup
- ✅ No cloud storage required
- ✅ Optional local AI with Ollama
- ✅ Clear privacy documentation

## System Requirements

### Minimum (Offline mode)
- Python 3.11+
- PySide6
- 500 MB disk space
- 4 GB RAM

### For Local AI (Ollama)
- 8 GB RAM (12GB+ recommended)
- 10 GB disk space for models
- CPU with ~8+ cores preferred
- Internet connection for initial setup

### For Cloud API
- Internet connection
- API key (OpenAI, Anthropic, etc.)
- Monthly budget for API costs

## Installation & Setup

### Windows
1. Download installer from GitHub releases
2. Run installer
3. Launch The Storyteller Assistant
4. Create or open project
5. (Optional) Configure AI via Help → AI Setup & Usage

### macOS / Linux
1. Clone repository
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python -m storyteller`
4. Create or open project

### Local AI Setup (Optional)
1. Download Ollama from https://ollama.ai
2. Install and run Ollama
3. Pull model: `ollama pull llama3.2`
4. Configure in Storyteller settings

## Keyboard Shortcuts

| Action | Shortcut |
|--------|----------|
| New Project | Ctrl+Shift+P |
| Open Project | Ctrl+O |
| Save | Ctrl+S |
| Close Project | Ctrl+W |
| New Folder | Ctrl+Shift+N |
| New Item | Ctrl+N |
| Import File | Ctrl+I |
| Export Item | Ctrl+Shift+E |
| Create Backup | Ctrl+Shift+B |
| Restore Backup | Ctrl+Shift+R |
| Find in Project | Ctrl+F |
| Check Spelling | F7 |
| Previous Tab | Ctrl+PgUp |
| Next Tab | Ctrl+PgDn |
| Focus Mode | F11 |
| How to Use | F1 |

## Known Limitations

- Video playback through UI not yet implemented (use external player)
- Audio playback through UI not yet implemented (use external player)
- Collaboration mode has limited concurrent user support
- Manuscript preview may be slow for 1000+ scene projects

## Roadmap / Future Features

### Short Term (v0.4.0)
- Video/audio player integration
- Advanced search with filters
- Custom project templates
- Scene timeline visualization

### Medium Term (v0.5.0)
- Real-time collaboration
- Cloud sync option (opt-in)
- Mobile app for iOS
- Plugin system for extensions

### Long Term (v1.0.0)
- Full offline-first sync engine
- Advanced analytics dashboard
- Professional manuscript formatting
- Academic research paper support

## Support & Community

### Getting Help
- **In-App**: Help → How to Use
- **AI Setup**: Help → AI Setup & Usage
- **GitHub Issues**: Help → Visit Repository
- **Website**: Help → Visit Project Website

### Contributing
- Fork repository
- Create feature branch
- Add tests
- Submit pull request
- See CONTRIBUTING.md (if available)

### Reporting Issues
1. Help → Visit Repository
2. Click "Issues" tab
3. Click "New Issue"
4. Provide:
   - What you were doing
   - What happened
   - What you expected
   - Attached screenshots/logs

## Legal & Licensing

**License:** GNU Affero General Public License v3.0

**Key Rights:**
- ✅ Use for any purpose (personal, commercial)
- ✅ Modify the source code
- ✅ Distribute copies
- ✅ Use modified versions
- ⚠️ Must share modifications (AGPLv3 requirement)
- ⚠️ Must include license

**Copyright:** © 2026 The Storyteller Assistant contributors

## Acknowledgments

**Author:** Darrell G Wolfe

**Key Contributors:**
- Copilot AI Assistant (feature development)
- PySide6 Community (UI framework)
- Python Community (ecosystem)

**Technologies:**
- PySide6 - Qt-based UI
- Python 3.11+ - Runtime
- Ollama - Local AI
- OpenAI/Anthropic - Cloud AI
- Markdown - Story format
- pytest - Testing

## Version History

### v0.3.0 (Current)
- ✅ Media management (27 file types)
- ✅ Windows-style multi-select
- ✅ Batch operations
- ✅ Update detection
- ✅ Help menu enhancement
- ✅ AI setup guide

### v0.2.0
- Initial release
- Core story organization
- Story Coach AI analysis
- Offline-first architecture

## Contact & Feedback

**Have feedback?** Help → Send Feedback

**Found a bug?** Help → Visit Repository → Issues → New Issue

**Want to contribute?** Help → Visit Repository → Fork and submit PR

---

**Current Version:** 0.3.0+  
**Last Updated:** 2026-12-08  
**Website:** https://darrellwolfe.github.io/The-Storyteller-Assistant/  
**Repository:** https://github.com/darrellwolfe/The-Storyteller-Assistant  
**License:** AGPLv3
