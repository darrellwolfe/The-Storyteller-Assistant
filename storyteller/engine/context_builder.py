from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from storyteller.engine.graph_manager import GraphManager
from storyteller.engine.relationship_explorer import build_relationships
from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class ContextBundle:
    entities: tuple[StoryEntity, ...]
    text: str


def _render_entity(
    entity: StoryEntity,
    project_root: Path,
    include_body: bool,
    relationships: tuple[str, ...] = (),
) -> list[str]:
    relative_path = entity.path.relative_to(project_root).as_posix()
    lines = [f"### {entity.title} ({entity.type})", f"File: {relative_path}"]
    if relationships:
        lines.append("Relationships: " + "; ".join(relationships))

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
    if include_body:
        lines.extend(["Content:", entity.body or "(empty)"])
    return lines


def build_context_bundle(
    selected_entity: StoryEntity,
    graph: GraphManager,
    entities: list[StoryEntity],
    project_root: Path,
    include_related: bool = True,
    include_body: bool = True,
) -> ContextBundle:
    project_root = project_root.resolve()
    included: list[StoryEntity] = [selected_entity]
    sections = ["# Story context", "", "## Selected item", ""]
    sections.extend(
        _render_entity(selected_entity, project_root, include_body)
    )

    if include_related:
        relationships_by_path: dict[str, list[str]] = {}
        entities_by_path: dict[str, StoryEntity] = {}
        for relationship in build_relationships(selected_entity, graph, entities):
            path = relationship.entity.path.as_posix()
            entities_by_path[path] = relationship.entity
            relationships_by_path.setdefault(path, []).append(relationship.label)

        related_entities = sorted(
            entities_by_path.values(),
            key=lambda entity: (entity.type.casefold(), entity.title.casefold()),
        )
        if related_entities:
            sections.extend(["", "## Directly related items", ""])
            for entity in related_entities:
                included.append(entity)
                sections.extend(
                    _render_entity(
                        entity,
                        project_root,
                        include_body,
                        tuple(relationships_by_path[entity.path.as_posix()]),
                    )
                )
                sections.append("")

    return ContextBundle(entities=tuple(included), text="\n".join(sections).rstrip())
