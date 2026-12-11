# AI Setup and Story Coach Usage

## What is Story Coach?

Story Coach is a local AI review tool in the **Story Coach** tab. It examines
your project context and returns findings and questions about continuity,
character consistency, or plot threads. It does not rewrite your story or edit
project files.

Story Coach currently supports **Ollama running locally on this computer**.
OpenAI, Anthropic Claude, GitHub Copilot, VS Code AI tools, and other cloud
APIs cannot be used as providers in this version. There is no API key field,
and no API keys or cloud service accounts are required.

## Privacy

When Ollama is running locally, story text is sent only to Ollama on
`127.0.0.1:11434`. It is not sent to GitHub or an OpenAI/Anthropic cloud API.
You should still review any model's local data practices before installing it.

## Install Ollama

1. Visit [Ollama](https://ollama.com/download).
2. Download the Windows installer.
3. Run the installer and keep Ollama running.
4. Open Windows Terminal or PowerShell.

Test the installation:

```powershell
ollama --version
```

## Install a Model

Start with a model appropriate for your computer:

```powershell
ollama pull llama3.2
```

See the [Ollama model library](https://ollama.com/library) for alternatives.
Smaller models usually use less memory and respond faster. Larger models may
need a modern GPU or several gigabytes of available RAM.

Verify that Ollama can see the model:

```powershell
ollama list
```

## Configure Storyteller

1. Open a project.
2. Select the right-side **Story Coach** tab.
3. Choose a review:
   - **Quick Check** for continuity and scene flow.
   - **Character Review** for behavior and consistency.
   - **Plot Thread Review** for loose or unresolved threads.
   - **Full Story Review** for the whole project.
4. Select **Check Ollama Setup**.
5. Choose an installed model in the **Model** menu.
6. Select **Start Review**.
7. A consent dialog shows the information that will be sent locally.
8. Approve the review to run it, or cancel.

The result appears in **Story Coach Notes**. Storyteller will not change the
story automatically.

## If Ollama Is Not Found

If the status says Ollama is not responding:

1. Open the Ollama desktop application.
2. Run `ollama list` in PowerShell.
3. If no models appear, run `ollama pull llama3.2`.
4. Return to Storyteller and choose **Check Ollama Setup** again.

Confirm that this address responds:

```powershell
curl http://127.0.0.1:11434/api/tags
```

## If a Model Is Missing

If Ollama lists no usable model, install one:

```powershell
ollama pull llama3.2
```

Then run **Check Ollama Setup** again.

## Scope and Performance

A review can use the current item and linked items, or the whole project.
Whole-project reviews send more context and take longer.

Typical local response times vary with the model, CPU, GPU, and project size.
Slow reviews are normal on systems with limited memory. Close memory-intensive
applications if the system becomes unresponsive.

## API Key and External Provider Support

The application does not currently integrate API keys or external providers.
Do not enter API keys into Storyteller's Ollama model field. If you need an
online provider such as OpenAI or Claude, it is not currently available in
Story Coach and would require a future app integration.

## Troubleshooting

- **Connection refused:** Start Ollama and retry setup.
- **No models found:** Run `ollama pull llama3.2`, then retry setup.
- **Model not found:** Select a model shown by `ollama list`.
- **Timeout or slow response:** Try a smaller model or whole-project scope.
- **Unexpected findings:** Treat them as review prompts, not facts or edits.

## Resources

- [Ollama download](https://ollama.com/download)
- [Ollama model library](https://ollama.com/library)
- [Storyteller repository](https://github.com/darrellwolfe/The-Storyteller-Assistant)
- [Storyteller feedback](https://github.com/darrellwolfe/The-Storyteller-Assistant/issues/new?template=feedback.yml)

---

**Version:** 0.3.3
