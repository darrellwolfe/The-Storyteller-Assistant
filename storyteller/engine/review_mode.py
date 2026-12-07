from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re

import frontmatter

from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class ReviewNotes:
    scene_path: Path
    notes_path: Path
    text: str


class ReviewNotesStore:
    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self.notes_root = self.project_root / ".storyteller" / "review-notes"

    def notes_path_for(self, scene: StoryEntity) -> Path:
        if scene.type.strip().casefold().rstrip("s") != "scene":
            raise ValueError("Review notes can only be attached to a scene.")
        scene_path = scene.path.resolve()
        try:
            relative_path = scene_path.relative_to(self.project_root)
        except ValueError as error:
            raise ValueError("The scene must be inside the open project.") from error

        slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", scene.title).strip("-._")
        slug = slug[:48] or "scene"
        digest = hashlib.sha256(relative_path.as_posix().encode("utf-8")).hexdigest()[:12]
        return self.notes_root / f"{slug}-{digest}.md"

    def load(self, scene: StoryEntity) -> ReviewNotes:
        notes_path = self.notes_path_for(scene)
        if not notes_path.is_file():
            return ReviewNotes(scene_path=scene.path, notes_path=notes_path, text="")
        post = frontmatter.load(notes_path)
        saved_scene_path = post.metadata.get("scene_path")
        expected_scene_path = scene.path.resolve().relative_to(
            self.project_root
        ).as_posix()
        if saved_scene_path != expected_scene_path:
            raise ValueError(
                f"Review notes at {notes_path} do not match the selected scene."
            )
        return ReviewNotes(
            scene_path=scene.path,
            notes_path=notes_path,
            text=post.content,
        )

    def save(self, scene: StoryEntity, text: str) -> ReviewNotes:
        notes_path = self.notes_path_for(scene)
        relative_scene_path = scene.path.resolve().relative_to(
            self.project_root
        ).as_posix()
        notes_path.parent.mkdir(parents=True, exist_ok=True)
        post = frontmatter.Post(
            text,
            type="review_note",
            title=f"Review notes - {scene.title}",
            scene_path=relative_scene_path,
        )
        temporary_path = notes_path.with_suffix(".tmp")
        temporary_path.write_text(frontmatter.dumps(post), encoding="utf-8")
        temporary_path.replace(notes_path)
        return ReviewNotes(
            scene_path=scene.path,
            notes_path=notes_path,
            text=text,
        )
