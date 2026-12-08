# Using AI with The Storyteller Assistant

## Overview

The Storyteller Assistant includes Story Coach, an AI-powered analysis tool that helps writers with feedback and questions about their stories. This guide explains the intended use, capabilities, and how to set up AI for your own installation.

## Intended Use of Story Coach

### What Story Coach Does ✅

Story Coach provides:
- **Feedback without rewrites** - Asks questions and identifies issues but never rewrites your prose
- **Continuity checking** - Tracks character positions, timelines, and plot consistency
- **Character consistency analysis** - Verifies character behavior matches established personality
- **Plot tracking** - Follows plot threads and identifies loose ends
- **Analysis of YOUR content** - Only examines your project files, never uploads to external services

### What Story Coach Does NOT Do ❌

Story Coach is intentionally limited:
- **Does not rewrite** your story - Maintains author voice and control
- **Does not upload data** - All analysis happens locally on your machine
- **Does not replace human editors** - Complements, not replaces, human feedback
- **Does not auto-complete** - You remain the writer and decision-maker
- **Does not change metadata automatically** - Suggests changes, doesn't apply them

## Philosophy: AI as Analysis Tool, Not Author

The Storyteller Assistant treats AI as a tool for analysis and feedback, not as a co-writer:

1. **Writer Remains in Control** - Every suggestion is optional
2. **Local Processing** - Your stories never leave your computer
3. **Transparency** - You see exactly what analysis is being done
4. **Privacy First** - No data collection or external APIs required
5. **Offline Capable** - Works without internet connection (after setup)

## Who Should Use Story Coach

**Perfect for:**
- Writers seeking objective feedback on plot consistency
- Authors tracking complex timelines across multiple scenes
- Writers verifying character behavior consistency
- Anyone wanting AI analysis without compromising privacy

**Not ideal for:**
- Writers seeking writing style critique (use human editors for this)
- Authors needing real-time collaboration features
- Those wanting AI-powered content generation

## Setting Up AI: Local vs. Cloud

The Storyteller Assistant supports two AI configurations:

### Option 1: Local AI (Recommended for Privacy)

Local AI runs on your machine and never connects to the internet.

**Prerequisites:**
- Ollama (free, open-source LLM server)
- 8GB RAM minimum (16GB recommended)
- 10GB+ disk space for models
- 2-5 minutes for initial model download

**Setup Steps:**

1. **Install Ollama**
   - Download from: https://ollama.ai
   - Install using the standard installer
   - Run once to set up

2. **Pull a Model**
   ```bash
   ollama pull llama3.2
   ```
   - First run downloads ~5-7 GB
   - Subsequent runs use cached model
   - Runs at ~15-20 tokens/second on average hardware

3. **Configure in Storyteller**
   - Open The Storyteller Assistant
   - Go to **Tools > Story Coach Settings** (or similar)
   - Ensure "Local Ollama" is selected
   - Set model to "llama3.2" (or your chosen model)
   - Start Story Coach to verify connection

**Advantages:**
- ✅ Complete privacy - nothing leaves your machine
- ✅ No API keys needed
- ✅ Works offline after setup
- ✅ No monthly fees
- ✅ Full control over model selection

**Disadvantages:**
- ❌ Requires local hardware
- ❌ Slower inference speed than cloud
- ❌ Initial 10GB download for model
- ❌ Uses local CPU/GPU resources

### Option 2: Cloud API (Faster, Remote)

Connect to external LLM services for faster processing.

**Supported Services:**
- OpenAI GPT-4
- Anthropic Claude
- Local Ollama server on another machine
- Other OpenAI-compatible APIs

**Setup Example (OpenAI):**

1. **Get API Key**
   - Create account at: https://platform.openai.com
   - Generate API key
   - Keep key secure (store in password manager)

2. **Configure in Storyteller**
   - Go to **Tools > Story Coach Settings**
   - Select "OpenAI API"
   - Paste API key
   - Save settings

3. **Monitor Usage**
   - OpenAI Dashboard shows token usage
   - Each analysis costs $0.01-$0.10 depending on scope
   - Set usage limits in OpenAI account to prevent surprises

**Advantages:**
- ✅ Faster processing (10x+ faster than local)
- ✅ No local hardware requirements
- ✅ Always latest models
- ✅ No download/setup needed

**Disadvantages:**
- ❌ Privacy concern - stories sent to external service
- ❌ Requires internet connection
- ❌ Monthly API costs
- ❌ Dependent on service uptime
- ❌ Terms of service may store data

## Detailed Setup Guide: Local Ollama

### Step 1: Install Ollama

**On Windows:**
1. Visit https://ollama.ai
2. Click "Download"
3. Download the Windows installer
4. Run the installer
5. Follow the installation wizard (all defaults are fine)
6. Ollama will start automatically

**On macOS:**
1. Download from https://ollama.ai
2. Install like any macOS app (drag to Applications)
3. Launch from Applications folder

**On Linux:**
```bash
curl https://ollama.ai/install.sh | sh
```

### Step 2: Verify Ollama Installation

Open terminal/PowerShell and test:

```bash
ollama --version
```

Should output version number like: `ollama version 0.1.0`

### Step 3: Pull a Model

Download the LLM model (this is a one-time ~5-7GB download):

```bash
ollama pull llama3.2
```

Output should show:
```
pulling manifest
pulling digest: ...
pulling digest: ...
100% ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 5.3 GB
verifying sha256 digest
writing manifest
removing any unused layers
success
```

**Alternative Models:**
- `llama3` - Larger, slower, better quality
- `llama3-70b` - Largest option (requires 40GB VRAM)
- `mistral` - Smaller, faster alternative
- `neural-chat` - Optimized for instruction following

### Step 4: Verify Model Downloaded

Test the model:

```bash
ollama run llama3.2
```

Should show a prompt:
```
>>> Send a message (/? for help)
```

Type and hit Enter:
```
>>> What is 2 + 2?
```

Should respond. Type `/bye` to exit.

### Step 5: Configure Storyteller

1. Open The Storyteller Assistant
2. Go to **Analysis** tab (usually 3rd or 4th tab)
3. Look for "AI Analysis Model" or "Analysis Settings"
4. Set:
   - **Model Selection**: llama3.2
   - **API Type**: Local Ollama (or similar)
   - **Ollama URL**: http://localhost:11434
5. Click **Test Connection** (if available)
6. Should show success message

### Step 6: Use Story Coach

1. Select a scene or project
2. Go to **Analysis** tab
3. Choose analysis type:
   - Continuity
   - Character Consistency
   - Plot Tracking
4. Click **Analyze**
5. Wait for results (30 seconds to 5 minutes depending on scope)

## Troubleshooting Setup

### "Connection refused" Error

**Problem:** Storyteller can't connect to Ollama

**Solutions:**
1. Verify Ollama is running:
   ```bash
   ollama list
   ```
   Should show your model
2. Check it's listening on port 11434:
   ```bash
   curl http://localhost:11434/api/tags
   ```
   Should return JSON
3. Try restarting Ollama application
4. Restart Storyteller

### "Model not found" Error

**Problem:** Ollama installed but model not downloaded

**Solution:**
```bash
ollama pull llama3.2
```

Wait for download to complete (5-10 minutes).

### "Slow response" or "Timeout"

**Problem:** Analysis takes too long or times out

**Causes:**
- Insufficient RAM (need 8GB minimum, 16GB recommended)
- Other applications consuming resources
- Large project scope (100+ scenes)

**Solutions:**
1. Close other applications
2. Try smaller scope (single scene vs. whole project)
3. Reduce concurrent tasks
4. Consider cloud API for faster processing

### "High CPU/GPU Usage"

**Problem:** Storyteller/Ollama using 100% CPU

**This is normal** during analysis. Ollama uses all available processing power for speed.

**To reduce:**
- Reduce model size (use `mistral` instead of `llama3`)
- Limit Ollama to fewer threads (advanced setting)
- Run analysis when other work isn't active

## Model Selection Guide

| Model | Size | Speed | Quality | RAM | Use Case |
|-------|------|-------|---------|-----|----------|
| **mistral** | 4B | ⚡ Fastest | Good | 8GB | Quick analysis, limited hardware |
| **llama3.2** | 11B | ⚡⚡ Fast | Excellent | 12GB | Recommended default |
| **llama3** | 13B | 🐢 Medium | Excellent | 16GB | Best quality if you have RAM |
| **llama3-70b** | 70B | 🐢🐢 Slow | Best | 40GB | Professional analysis only |

**Recommendation:** Start with `llama3.2` - best balance of speed, quality, and hardware requirements.

## Privacy & Security

### Local Ollama (Fully Private)

- ✅ Stories never leave your computer
- ✅ No network calls to external services
- ✅ No data collection or logging
- ✅ You own and control all data
- ✅ Runs offline after setup
- ⚠️ Install Ollama from official source only

### Cloud API (Privacy Trade-off)

**OpenAI:**
- Stories sent to OpenAI servers for processing
- Retained according to their privacy policy
- Covered by OpenAI's business agreement (if paid tier)
- API calls are logged on your OpenAI dashboard

**What OpenAI does:**
- Processes your text through GPT
- Returns analysis results
- Stores API usage for billing
- May use data for model improvement (unless opted out)

**Recommendation:**
- Use local Ollama for private stories
- Use cloud API for public/published works
- Never send unpublished personal fiction to cloud services without understanding terms

## Performance Expectations

### Local Ollama (llama3.2)

| Task | Time | Hardware |
|------|------|----------|
| Single scene analysis | 1-2 min | Ryzen 5 / i5 |
| 10 scene continuity | 5-10 min | Ryzen 5 / i5 |
| Whole project (50 scenes) | 30-60 min | Ryzen 7 / i7 |
| Character consistency | 2-5 min | Average hardware |

### Cloud API (OpenAI GPT-4)

| Task | Time | Cost |
|------|------|------|
| Single scene analysis | 10-30 sec | ~$0.02 |
| 10 scene continuity | 30-60 sec | ~$0.10 |
| Whole project | 2-5 min | ~$0.50-$1.00 |

**Local is slower but free. Cloud is faster but costs money.**

## Switching Between Local and Cloud

The Storyteller Assistant makes it easy to switch:

1. Set up both Ollama (local) and API key (cloud)
2. In Settings, choose which one to use
3. Switch anytime without reconfiguring
4. No stories are retained either way

## Recommended Workflow

For best results:

1. **Daily Writing** - Use local Ollama (private, free)
2. **Before Submission** - Use cloud API for final quality check (faster feedback)
3. **For Feedback** - Run multiple analyses to triangulate issues
4. **For Experiments** - Use local to avoid API costs

## Ethical AI Use

Using AI responsibly in writing:

✅ **Do:**
- Use AI analysis to improve your own craft
- Acknowledge AI tools in author's notes if appropriate
- Use Story Coach to identify issues, not replace your judgment
- Maintain your unique author voice
- Review and approve all AI suggestions before implementing

❌ **Don't:**
- Use AI to generate story content and claim it's your writing
- Rely solely on AI feedback without human readers
- Use AI analysis of other people's work without permission
- Bypass the writing process with AI assistance
- Treat AI analysis as absolute truth

## Resources

- **Ollama Official**: https://ollama.ai
- **Model Library**: https://ollama.ai/library
- **OpenAI API**: https://platform.openai.com
- **Storyteller Repo**: https://github.com/darrellwolfe/The-Storyteller-Assistant
- **Story Coach Docs**: MEDIA_AND_MULTISELECT.md (see Analysis section)

## Support

Having trouble with AI setup?

1. Check **TROUBLESHOOTING_AI.md** in the project
2. See **USER_AND_AI_USAGE_GUIDELINES.md** for ethical guidelines
3. File an issue: https://github.com/darrellwolfe/The-Storyteller-Assistant/issues
4. Include:
   - Operating system
   - Ollama/API version
   - Error message
   - Steps to reproduce

---

**Version:** 0.3.0  
**Last Updated:** 2026-12-08  
**AI Setup Type:** Local Ollama + Cloud API compatible
