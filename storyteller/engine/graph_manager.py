from __future__ import annotations

from pathlib import Path

import networkx as nx
import re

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
            if entity.type.strip().casefold().rstrip("s") == "scene":
                character_titles = [
                    candidate
                    for candidate in entities
                    if candidate.type.strip().casefold().rstrip("s") == "character"
                    and candidate.title.strip()
                ]
                normalized_body = self._normalize_name(entity.body)
                for character in character_titles:
                    if self._name_mentioned(normalized_body, character.title):
                        pair = (
                            entity.path.as_posix(),
                            character.path.as_posix(),
                            "features_character",
                        )
                        relationships.append(pair)
                        self.graph.add_edge(
                            pair[0],
                            pair[1],
                            relation="features_character",
                        )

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

    @staticmethod
    def _normalize_name(value: str) -> str:
        return (
            str(value)
            .replace("\u2018", "'")
            .replace("\u2019", "'")
            .replace("\u201b", "'")
            .casefold()
        )

    @classmethod
    def _name_mentioned(cls, normalized_text: str, title: str) -> bool:
        normalized_title = cls._normalize_name(title).strip()
        if not normalized_title:
            return False
        escaped_title = re.escape(normalized_title)
        return re.search(
            rf"(?<![A-Za-z0-9]){escaped_title}(?![A-Za-z0-9])",
            normalized_text,
        ) is not None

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
