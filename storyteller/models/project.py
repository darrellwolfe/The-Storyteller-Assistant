from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


PRESET_ENTITY_TYPES = (
    "note",
    "scene",
    "character",
    "location",
    "plotline",
    "magic system",
    "progression",
    "research",
    "inbox",
)

ROUTABLE_ENTITY_TYPES = frozenset(
    (*PRESET_ENTITY_TYPES, "asset")
)


@dataclass
class StoryEntity:
    path: Path
    type: str = "scene"
    title: str = "Untitled"
    body: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def content(self) -> str:
        return self.body

    @property
    def relative_path(self) -> str:
        return self.path.as_posix()


@dataclass
class Project:
    root: Path
    name: str
    target_word_count: int | None = None
    manuscript_title: str = ""
    copyright_text: str = ""
    dedication: str = ""
    author_name: str = ""
    directories: dict[str, str] = field(
        default_factory=lambda: {
            "Scenes": "scene",
            "Characters": "character",
            "Locations": "location",
            "Plotlines": "plotline",
            "Magic Systems": "magic system",
            "Progressions": "progression",
            "Research": "research",
            "Notes": "note",
            "Assets": "asset",
            "Inbox": "inbox",
        }
    )
