from __future__ import annotations

from pathlib import Path

import networkx as nx

from storyteller.models.project import StoryEntity


class GraphManager:
    def __init__(self):
        self.graph = nx.MultiGraph()

    def rebuild(self, entities: list[StoryEntity]) -> list[tuple[str, str, str]]:
        self.graph.clear()
        for entity in entities:
            path = entity.path.as_posix()
            self.graph.add_node(path, type=entity.type, title=entity.title)

        relationships: list[tuple[str, str, str]] = []
        for entity in entities:
            for field_name, relation, target_type in (
                ("characters", "features_character", "character"),
                ("pov", "features_pov", "character"),
                ("locations", "occurs_at", "location"),
                ("plotlines", "uses_plotline", "plotline"),
            ):
                values = entity.metadata.get(field_name, [])
                if not isinstance(values, list):
                    values = [values] if values else []
                for value in values:
                    matches = [
                        candidate.path
                        for candidate in entities
                        if candidate.type.rstrip("s").lower() == target_type
                        and str(candidate.title).lower() == str(value).lower()
                    ]
                    for target in matches:
                        pair = (entity.path.as_posix(), target.as_posix(), relation)
                        relationships.append(pair)
                        self.graph.add_edge(pair[0], pair[1], relation=relation)
        return relationships

    def neighbors(self, path: Path) -> list[str]:
        key = path.as_posix()
        if key not in self.graph:
            return []
        return [str(Path(node)) for node in self.graph.neighbors(key)]

    def relationships(self, path: Path) -> list[tuple[str, str]]:
        key = path.as_posix()
        if key not in self.graph:
            return []
        return [
            (
                Path(target if source == key else source).as_posix(),
                str(attributes["relation"]),
            )
            for source, target, _edge_key, attributes in self.graph.edges(
                key, keys=True, data=True
            )
        ]
