from __future__ import annotations

from pathlib import Path
from typing import Iterable

from docx import Document

from storyteller.models.project import StoryEntity


def ordered_scenes(entities: Iterable[StoryEntity]) -> list[StoryEntity]:
    scenes = [
        entity
        for entity in entities
        if entity.type.strip().casefold() in {"scene", "scenes"}
    ]

    def story_day(entity: StoryEntity) -> float:
        value = entity.metadata.get("story_day")
        if isinstance(value, bool):
            return float("inf")
        if isinstance(value, (int, float)):
            return float(value) if value >= 1 else float("inf")
        try:
            number = float(str(value).strip())
            return number if number >= 1 else float("inf")
        except (TypeError, ValueError):
            return float("inf")

    def sort_order(entity: StoryEntity) -> float:
        value = entity.metadata.get("sort_order")
        if isinstance(value, bool):
            return float("inf")
        try:
            return float(value)
        except (TypeError, ValueError):
            return float("inf")

    return sorted(
        scenes,
        key=lambda entity: (
            story_day(entity),
            sort_order(entity),
            entity.title.casefold(),
            str(entity.path).casefold(),
        ),
    )


def assemble_markdown(
    scenes: Iterable[StoryEntity],
    title: str = "",
    copyright_text: str = "",
    dedication: str = "",
) -> str:
    front_pages = []
    if title:
        front_pages.extend([f"# {title}", "", ""])
    if copyright_text:
        front_pages.extend([copyright_text, "", ""])
    if dedication:
        front_pages.extend(["# Dedication", "", dedication, "", ""])
    body = ["# Manuscript", ""]
    for scene in ordered_scenes(scenes):
        body.extend([f"# {scene.title}", "", scene.body.rstrip(), ""])
    return "\n".join(front_pages + body).rstrip() + "\n"


def export_markdown(
    destination: Path,
    scenes: Iterable[StoryEntity],
    title: str = "",
    copyright_text: str = "",
    dedication: str = "",
) -> Path:
    destination = destination.expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        assemble_markdown(scenes, title, copyright_text, dedication),
        encoding="utf-8",
    )
    return destination


def export_docx(
    destination: Path,
    scenes: Iterable[StoryEntity],
    title: str = "",
    copyright_text: str = "",
    dedication: str = "",
) -> Path:
    destination = destination.expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    section = document.sections[0]
    section.top_margin = 914400
    section.bottom_margin = 914400
    section.left_margin = 914400
    section.right_margin = 914400

    if title:
        document.add_heading(title, level=1)
        document.add_page_break()
    if copyright_text:
        document.add_paragraph(copyright_text)
        document.add_page_break()
    if dedication:
        document.add_heading("Dedication", level=1)
        document.add_paragraph(dedication)
        document.add_page_break()

    for scene in ordered_scenes(scenes):
        document.add_heading(scene.title, level=1)
        for paragraph in scene.body.replace("\r\n", "\n").split("\n\n"):
            text = paragraph.strip()
            if text:
                document.add_paragraph(text)
    document.save(str(destination))
    return destination
