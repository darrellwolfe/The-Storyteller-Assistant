from __future__ import annotations

from pathlib import Path
from typing import Any

import frontmatter

from storyteller.models.project import StoryEntity


class MetadataParser:
    @staticmethod
    def parse(path: Path, inferred_type: str | None = None) -> StoryEntity:
        post = frontmatter.load(path)
        metadata: dict[str, Any] = dict(post.metadata)
        explicit_type = str(metadata.get("type") or "").strip()
        entity_type = (
            explicit_type
            or str(inferred_type or path.parent.name.lower().rstrip("s") or "inbox").strip()
        )
        title = str(metadata.get("title") or path.stem)
        return StoryEntity(
            path=path,
            type=entity_type,
            title=title,
            body=post.content,
            metadata=metadata,
        )

    @staticmethod
    def save(entity: StoryEntity) -> None:
        metadata = dict(entity.metadata)
        metadata["type"] = entity.type
        metadata["title"] = entity.title
        post = frontmatter.Post(entity.body, **metadata)
        entity.path.parent.mkdir(parents=True, exist_ok=True)
        entity.path.write_text(frontmatter.dumps(post), encoding="utf-8")
