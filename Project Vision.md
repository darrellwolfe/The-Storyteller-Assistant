# The Storyteller Assistant

## Vision

The Storyteller Assistant is a modern desktop-first writing application for authors.

It combines the organizational strengths of Scrivener, the openness of Markdown, the relationship modeling of a graph database, and optional AI-powered analysis.

The software is NOT an AI writer.

The software is a Story Operating System.

## Core Philosophy

### User Ownership

- Store content in Markdown (.md) files
- Avoid proprietary document formats
- Allow projects to be edited outside the application
- Remain usable if the application disappears

### Offline First

- Works fully offline
- AI optional
- Cloud sync optional

### Deterministic Core

Relationships, search, filtering, metadata, timelines, and queries are generated through deterministic code.

AI may enhance but never become required.

## Technology Stack

### Desktop

- Python
- PySide6 (Qt)

### Backend

- watchdog
- sqlite3
- python-frontmatter
- pyyaml
- rapidfuzz
- networkx

### Storage

- Markdown files (source of truth)
- SQLite cache database

## Project Structure

```text
MyNovel/
├── Scenes/
├── Characters/
├── Locations/
├── Plotlines/
├── Research/
├── Assets/
├── Inbox/
└── storyteller.json
```

## File Format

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

Users should rarely see this directly. The UI edits this structure visually.

## Story Engine

Responsibilities:

- Parse markdown
- Build relationships
- Maintain graph
- Support queries
- Generate views
- Support AI context retrieval

## Relationship System

Node types:

- Scene
- Character
- Location
- Plotline
- Research

Relationships are automatically generated and never manually maintained.

## Dynamic Schema

Users can create custom entity types such as:

- Kingdoms
- Artifacts
- Factions
- Witnesses
- Evidence
- Planets

## Search & Filtering

Support:

- Full text search
- Metadata search
- Relationship search

Most users use visual filters.

Advanced users may eventually use StoryQL.

Example:

```sql
SELECT scenes
WHERE character = 'Sarah'
AND plotline = 'Missing Artifact'
```

## Timeline View

Generated from metadata.

Features:

- Drag and drop ordering
- Gap detection
- Continuity validation

## Character View

User-authored:

- Biography
- Description

Generated:

- Scene appearances
- Locations visited
- Plotline involvement

Generated content is calculated, not stored.

## Plotline and Arc Views

Plotlines are filterable story arcs rather than flat relationship tags. Users
may optionally attach scene beats or project-defined milestones to a plotline.
The generated timeline can show plotline swimlanes and a plotline detail view
while keeping source metadata in Markdown.

## Character Progression

Power and progression are flexible, user-defined tables rather than a fixed
database of LitRPG fields. Each character can maintain an editable history with
custom columns for power, abilities, stats, skills, classes, items, ranks,
or any project-specific concept. Tables derive charts and comparisons without
changing scene documents.

## Review Mode

Review scenes in story order with derived continuity warnings while keeping
scene prose read-only. Author-authored review notes are separate from the
scene documents.

## Inbox System

New content lands in Inbox until classified as:

- Scene
- Character
- Plotline
- Research

Voice notes may also be captured into Inbox with an optional, fully local
transcription workflow. The original recording remains an ordinary project
asset linked from the Markdown note.

## Reference Wiki

The Reference Wiki is a separate, offline encyclopedia of writing-craft and
worldbuilding concepts. It is browsable without a project and offers context
for learning, not choices that populate or change a user's story. Reference
content and application source are licensed together under AGPL-3.0. User-owned
project files and third-party dependencies are not included in that license.
The Wiki is browsable through topic folders, including character arcs, fantasy
characters, plot arc types, and related writing references.

## AI System

AI is optional and provider-based.

Planned providers:

- OpenAI
- Claude
- Gemini
- Ollama
- Local models

The initial implementation supports local Ollama analysis. Cloud provider
adapters are not enabled.

AI focuses on:

- Continuity checking
- Timeline validation
- Character consistency
- Plot thread tracking
- Research assistance

## Sync Philosophy

Use existing folder synchronization:

- OneDrive
- Dropbox
- Google Drive
- Box
- Synology
- NAS

The Android companion follows the same principle: it opens folders exposed by
Android's system file picker and relies on the selected provider for sync and
offline availability. The app does not add its own cloud service.

No proprietary cloud storage.

## Success Criteria

A user can:

1. Write inside the application.
2. Open project files in VS Code.
3. Edit files manually.
4. Use AI against project files.
5. Reopen the application.
6. Continue without corruption.

Markdown files remain the source of truth.
