As a novelist, I want to create scenes independently, so that I can reorganize my story without copying text.

As a writer, I want metadata fields exposed through dropdowns, so that I never need to edit YAML manually.

As a power user, I want access to the underlying markdown files, so that I retain ownership of my content.

AI: As a geek minded yet purist creative, I want to use AI when I see fit for editing, pointing out story holes and flaws, and as an assistant. Under no circumstances should AI ever write my story for me, not even a senetence. AI can act as an editor speaking to the craft elements, but never write for me. 

## Phase 3 AI behavior boundary

AI may provide evidence-based analysis, editorial observations, and questions
for the author. It must not generate, rewrite, paraphrase, continue, or suggest
replacement story prose, dialogue, plot events, or character actions. Analysis
is optional, user-triggered, and never writes to Markdown files. The initial
provider is local Ollama; project text is shown for review and requires
explicit approval before it is sent to the local service.

## Phase 4 Review Mode

Review Mode presents scenes in story-day order, shows their current timeline
warnings, and keeps scene prose read-only. User-authored review notes are stored
as separate Markdown files under the project's `.storyteller/review-notes`
directory and never modify scene prose or metadata.
