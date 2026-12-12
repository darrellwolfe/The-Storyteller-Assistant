# AI Setup and Story Coach Usage

## What is Story Coach?

Story Coach reviews your writing and asks evidence-based questions about
continuity, character consistency, and plot threads. It does not rewrite scenes,
continue the story, or change project files automatically.

Story Coach currently uses a local Ollama AI engine. You do not need an API key,
OpenAI account, Claude account, or cloud subscription.

## The Easy Setup

You do not need to use a terminal or enter commands.

### 1. Install Ollama

1. Open the [Ollama download page](https://ollama.com/download).
2. Download the Windows installer.
3. Run the installer.
4. Open the Ollama app if it does not open automatically.

The Ollama app stays on your computer. It provides the local AI engine used by
Story Coach.

### 2. Choose a Local Model

Ollama needs at least one model installed.

1. Open the Ollama app.
2. Look for the model or library section.
3. Install `llama3.2` for a good starting model.
4. Wait for the download to finish.

Larger models may use more memory and take longer to respond. If `llama3.2` is
too slow, Storyteller can use another smaller model that you install in Ollama.

### 3. Check the Setup in Storyteller

1. Open a project.
2. Select the **Story Coach** tab on the right.
3. Choose a review:
   - **Quick Check**
   - **Character Review**
   - **Plot Thread Review**
   - **Full Story Review**
4. Select **Check Ollama Setup**.
5. Choose the installed model in the **Model** menu.
6. Select **Start Review**.

If the setup check succeeds, it will say Ollama is ready and show the models
available on this computer.

## Privacy

When Ollama is running locally, story text is sent only to Ollama on this
computer. It is not sent to GitHub, OpenAI, Anthropic, or another cloud AI
provider by Storyteller.

AI findings are suggestions, not facts. They appear in **Story Coach Notes** and
never edit your story files without further explicit action.

## If Ollama Is Not Found

1. Open the Ollama app.
2. Confirm Ollama is running.
3. Confirm that a model has downloaded.
4. Return to Storyteller and select **Check Ollama Setup** again.

You do not need to enter commands for ordinary setup.

## If a Model Is Missing

Open Ollama and install a model first. Then return to Storyteller and choose
**Check Ollama Setup**. If the model menu is empty, Ollama has not found any
installed model yet.

## Performance

Local AI is private but may be slower than a hosted service.

- Smaller models respond faster and need less memory.
- Larger models may give more detailed reviews but may take longer.
- Whole-project reviews send more context and take longer.
- A slow computer may take several minutes for a review.
- Close other memory-heavy applications if Ollama becomes slow.

## API Keys and Other AI Providers

Storyteller does not currently connect to OpenAI, Anthropic Claude, Gemini,
GitHub Copilot, or other cloud APIs. There is no API key field and no cloud
connection is required for local Ollama.

## Advanced Troubleshooting

Command-line checks are optional and intended for technical users:

```powershell
ollama --version
ollama list
ollama pull llama3.2
curl http://127.0.0.1:11434/api/tags
```

## Resources

- [Ollama download](https://ollama.com/download)
- [Ollama model library](https://ollama.com/library)
- [Storyteller repository](https://github.com/darrellwolfe/The-Storyteller-Assistant)
- [Storyteller feedback](https://github.com/darrellwolfe/The-Storyteller-Assistant/issues/new?template=feedback.yml)
