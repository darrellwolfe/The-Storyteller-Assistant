from pathlib import Path
from typing import Any

import yaml

from storyteller.ai.models import MAX_ANALYSIS_CONTEXT_CHARACTERS
from storyteller.models.project import StoryEntity


def build_project_context(
    entities: list[StoryEntity],
    project_root: Path,
    include_types: set[str] | None = None,
) -> str:
    if not entities:
        raise ValueError("The project has no Markdown items to analyze.")
    if include_types is not None:
        normalized_types = {
            entity_type.strip().casefold().rstrip("s")
            for entity_type in include_types
        }
        entities = [
            entity
            for entity in entities
            if entity.type.strip().casefold().rstrip("s") in normalized_types
        ]
    if not entities:
        raise ValueError("The project has no Markdown items matching the review scope.")
    project_root = project_root.resolve()
    sections = ["# Project story context"]
    ordered_entities = sorted(
        entities,
        key=lambda entity: entity.path.as_posix().casefold(),
    )
    for entity in ordered_entities:
        try:
            relative_path = entity.path.resolve().relative_to(project_root).as_posix()
        except ValueError as error:
            raise ValueError(
                f"Story file is outside the project: {entity.path}"
            ) from error

        lines = [
            "",
            f"## {entity.title} ({entity.type})",
            f"File: {relative_path}",
        ]
        metadata: dict[str, Any] = {
            key: value
            for key, value in entity.metadata.items()
            if key not in {"type", "title", "sort_order"}
        }
        if metadata:
            lines.extend(
                [
                    "Metadata:",
                    yaml.safe_dump(
                        metadata,
                        allow_unicode=True,
                        sort_keys=True,
                        default_flow_style=False,
                    ).rstrip(),
                ]
            )
        lines.extend(["Content:", entity.body or "(empty)"])
        sections.extend(lines)

    context = "\n".join(sections)
    if len(context) > MAX_ANALYSIS_CONTEXT_CHARACTERS:
        raise ValueError(
            "Project context exceeds "
            f"{MAX_ANALYSIS_CONTEXT_CHARACTERS:,} characters. "
            "Choose the selected-item scope or reduce the project context."
        )
    return context
