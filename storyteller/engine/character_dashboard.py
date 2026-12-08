from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from storyteller.engine.timeline import build_timeline
from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class CharacterAppearance:
    scene: StoryEntity
    story_day: str
    role: str


@dataclass(frozen=True)
class CharacterDashboard:
    character: StoryEntity
    appearances: tuple[CharacterAppearance, ...]
    locations: tuple[str, ...]
    plotlines: tuple[str, ...]


def _values(value: Any) -> list[str]:
    if isinstance(value, (list, tuple, set)):
        return [
            str(item).strip()
            for item in value
            if item is not None and str(item).strip()
        ]
    if value is None:
        return []
    text = str(value).strip()
    return [text] if text else []


def _mentions_character(scene_body: str, character_name: str) -> bool:
    name = character_name.strip()
    if not name:
        return False
    pattern = re.compile(
        rf"(?<![\w-]){re.escape(name)}(?![\w-])",
        flags=re.IGNORECASE,
    )
    return pattern.search(scene_body) is not None


def build_character_dashboard(
    character: StoryEntity,
    entities: list[StoryEntity],
) -> CharacterDashboard:
    if character.type.strip().casefold().rstrip("s") != "character":
        raise ValueError("A character dashboard requires a character entity.")

    character_name = character.title.strip().casefold()
    appearances: list[CharacterAppearance] = []
    locations: dict[str, str] = {}
    plotlines: dict[str, str] = {}

    for timeline_scene in build_timeline(entities).scenes:
        scene = timeline_scene.entity
        is_character = any(
            name.casefold() == character_name
            for name in _values(scene.metadata.get("characters"))
        )
        is_pov = str(scene.metadata.get("pov", "")).strip().casefold() == character_name
        is_mentioned = _mentions_character(scene.body, character.title)
        if not is_character and not is_pov and not is_mentioned:
            continue

        roles = []
        if is_character:
            roles.append("Character")
        if is_pov:
            roles.append("POV")
        if is_mentioned and not is_character and not is_pov:
            roles.append("Mentioned in text")
        appearances.append(
            CharacterAppearance(
                scene=scene,
                story_day=str(scene.metadata.get("story_day", "") or "Unassigned"),
                role=", ".join(roles),
            )
        )
        for location in _values(scene.metadata.get("locations")):
            locations.setdefault(location.casefold(), location)
        for plotline in _values(scene.metadata.get("plotlines")):
            plotlines.setdefault(plotline.casefold(), plotline)

    return CharacterDashboard(
        character=character,
        appearances=tuple(appearances),
        locations=tuple(sorted(locations.values(), key=str.casefold)),
        plotlines=tuple(sorted(plotlines.values(), key=str.casefold)),
    )
