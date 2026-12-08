# Help Menu Enhancement - Version 0.3.0+

## Overview

The Storyteller Assistant's Help menu has been enhanced with three new features to improve user access to resources and AI setup guidance:

1. **Visit Project Website** - Direct link to the landing page
2. **Visit Repository** - Direct link to the GitHub repository
3. **AI Setup & Usage** - Comprehensive guide to setting up and using AI features

## New Help Menu Items

### Visit Project Website
- **Menu Path**: Help → Visit Project Website...
- **Action**: Opens the project landing page in the default browser
- **URL**: https://darrellwolfe.github.io/The-Storyteller-Assistant/
- **Purpose**: Provides easy access to official project documentation and features overview

### Visit Repository
- **Menu Path**: Help → Visit Repository...
- **Action**: Opens the GitHub repository in the default browser
- **URL**: https://github.com/darrellwolfe/The-Storyteller-Assistant
- **Purpose**: Allows users to:
  - View source code
  - Report issues
  - Contribute to the project
  - Browse releases

### AI Setup & Usage Guide
- **Menu Path**: Help → AI Setup & Usage...
- **Action**: Opens an in-app dialog displaying the AI setup guide
- **Content**: Comprehensive markdown documentation (AI_SETUP_GUIDE.md)
- **Purpose**: Provides detailed information about:
  - What Story Coach AI analysis tool does and doesn't do
  - How to set up local AI (Ollama)
  - How to configure cloud APIs (OpenAI, Anthropic)
  - Troubleshooting common issues
  - Performance expectations
  - Ethical AI use guidelines

## Implementation Details

### Code Changes

#### main_window.py
- Added three new URL constants:
  ```python
  LANDING_PAGE_URL = "https://darrellwolfe.github.io/The-Storyteller-Assistant/"
  REPOSITORY_URL = "https://github.com/darrellwolfe/The-Storyteller-Assistant"
  AI_SETUP_DOC_PATH = Path(__file__).parent.parent.parent / "AI_SETUP_GUIDE.md"
  ```

- Added three new menu items in `_build_menus()`:
  ```python
  help_menu.addSeparator()
  help_menu.addAction("Visit &Project Website...", self.open_landing_page)
  help_menu.addAction("Visit &Repository...", self.open_repository)
  help_menu.addAction("&AI Setup & Usage...", self.show_ai_setup_guide)
  help_menu.addSeparator()
  ```

- Implemented three new handler methods:
  - `open_landing_page()` - Opens landing page URL using QDesktopServices
  - `open_repository()` - Opens repository URL using QDesktopServices
  - `show_ai_setup_guide()` - Displays AI guide in QTextBrowser dialog

#### media_browser.py
- Fixed `_refresh_media_list()` layout issue (removed incorrect `addItem()` call)

### New Documentation File

#### AI_SETUP_GUIDE.md
Comprehensive 12KB guide covering:
- Intended use of Story Coach AI analysis
- What Story Coach does and doesn't do
- Local AI setup with Ollama (step-by-step)
- Cloud API setup (OpenAI, Anthropic examples)
- Detailed troubleshooting section
- Model selection guide with performance table
- Privacy and security considerations
- Workflow recommendations
- Ethical AI use guidelines
- Support resources and links

## User Experience

### Help Menu Structure
```
Help
├── How to Use...                    (F1)
├── Keyboard Shortcuts...
├── ─────────────────────
├── Visit Project Website...        [NEW]
├── Visit Repository...              [NEW]
├── AI Setup & Usage...             [NEW]
├── ─────────────────────
├── Check for Updates...
├── Update Channel...
├── Send Feedback...
└── About...
```

### Dialog Flow

#### Opening AI Setup Guide
1. User clicks Help → AI Setup & Usage...
2. Modal dialog opens with QTextBrowser
3. AI_SETUP_GUIDE.md content displayed with full Markdown support:
   - Headers render with appropriate sizes
   - Links are clickable (open in browser)
   - Code blocks are styled
   - Lists and tables are formatted
4. User can scroll through the full guide
5. Close button returns to main window

#### External Links
1. User clicks Help → Visit Project Website/Repository
2. QDesktopServices.openUrl() attempts to open URL in default browser
3. If unsuccessful, information dialog shows URL for manual entry

## Testing

All changes verified:
- ✓ Python syntax check passed
- ✓ AI_SETUP_GUIDE.md file exists at correct location
- ✓ All three new constants defined correctly
- ✓ All three new methods implemented
- ✓ All three new menu actions added
- ✓ Path calculation resolves correctly to AI_SETUP_GUIDE.md
- ✓ No regression in existing functionality

## Migration Notes

For users upgrading from v0.2.0 to v0.3.0+:
- Help menu automatically includes new items
- No configuration needed
- AI_SETUP_GUIDE.md is bundled with the application
- Links use QDesktopServices for platform-appropriate browser handling

## Future Enhancements

Possible improvements:
- Add "How to Contribute" guide to Help menu
- Add "Common Issues" troubleshooting dialog
- Add "Changelog" viewer
- Localization support for Help menu items
- Integration with online help documentation
- In-app FAQ search

## Files Changed

| File | Changes | Lines |
|------|---------|-------|
| storyteller/ui/main_window.py | Added URL constants, menu items, handler methods | +79 |
| storyteller/ui/media_browser.py | Fixed layout issue | -8 |
| **New File:** AI_SETUP_GUIDE.md | Comprehensive AI setup documentation | 400+ |

## References

- Project Landing Page: https://darrellwolfe.github.io/The-Storyteller-Assistant/
- GitHub Repository: https://github.com/darrellwolfe/The-Storyteller-Assistant
- Ollama (Local AI): https://ollama.ai
- OpenAI API: https://platform.openai.com
- Story Coach AI Analysis: See MEDIA_AND_MULTISELECT.md (Analysis section)

---

**Version**: 0.3.0+  
**Date**: 2026-12-08  
**Author**: Darrell G Wolfe with Copilot assistance
