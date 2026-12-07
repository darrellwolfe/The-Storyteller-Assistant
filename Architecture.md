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

### GraphManager
- Maintain entity relationships
- Support graph queries

### FileWatcher
- Detect create/modify/delete
- Trigger reindexing

## Storage
- Markdown files
- SQLite cache
- Entity schemas

## AI Layer
Provider-based architecture:
- OpenAI
- Claude
- Gemini
- Ollama

## UI
- Navigator
- Editor
- Metadata Inspector
- Timeline
- Relationship Graph
