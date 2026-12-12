from __future__ import annotations

from dataclasses import dataclass

from storyteller.engine.graph_manager import GraphManager
from storyteller.models.project import StoryEntity


CORE_RELATIONSHIP_TYPES = frozenset(
    {"scene", "character", "location", "plotline"}
)


@dataclass(frozen=True)
class EntityRelationship:
    entity: StoryEntity
    relation: str
    label: str


def build_relationships(
    selected_entity: StoryEntity,
    graph: GraphManager,
    entities: list[StoryEntity],
) -> list[EntityRelationship]:
    selected_type = selected_entity.type.strip().casefold().rstrip("s")
    if selected_type not in CORE_RELATIONSHIP_TYPES:
        return []
    labels = {
        "features_character": (
            "Character in scene" if selected_type == "scene" else "Appears in scene"
        ),
        "features_pov": (
            "POV character" if selected_type == "scene" else "POV in scene"
        ),
        "occurs_at": "Location" if selected_type == "scene" else "Scene location",
        "uses_plotline": "Plotline" if selected_type == "scene" else "Involved in scene",
    }
    entities_by_path = {
        entity.path.as_posix(): entity
        for entity in entities
        if entity.type.strip().casefold().rstrip("s") in CORE_RELATIONSHIP_TYPES
    }
    relationships = []
    for related_path, relation in graph.relationships(selected_entity.path):
        related_entity = entities_by_path.get(related_path)
        if related_entity is None:
            continue
        relationships.append(
            EntityRelationship(
                entity=related_entity,
                relation=relation,
                label=labels.get(relation, "Related"),
            )
        )
    return sorted(
        relationships,
        key=lambda relationship: (
            relationship.entity.type.casefold(),
            relationship.entity.title.casefold(),
            relationship.label.casefold(),
        ),
    )
