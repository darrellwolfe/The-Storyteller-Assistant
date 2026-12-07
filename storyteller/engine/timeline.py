from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class TimelineScene:
    entity: StoryEntity
    story_day: int | None
    display_day: str
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class TimelineReport:
    scenes: tuple[TimelineScene, ...]
    gaps: tuple[tuple[int, int], ...]


def _parse_story_day(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value >= 1 else None
    if isinstance(value, float):
        return int(value) if math.isfinite(value) and value.is_integer() and value >= 1 else None
    if isinstance(value, str):
        text = value.strip()
        try:
            number = float(text)
        except ValueError:
            return None
        if math.isfinite(number) and number.is_integer() and number >= 1:
            return int(number)
    return None


def _has_metadata_value(value: Any) -> bool:
    if isinstance(value, (list, tuple, set)):
        return any(str(item).strip() for item in value)
    return bool(str(value).strip()) if value is not None else False


def _metadata_values(value: Any) -> list[str]:
    values = value if isinstance(value, list) else [value] if value else []
    return [str(item).strip() for item in values if str(item).strip()]


def build_timeline(entities: list[StoryEntity]) -> TimelineReport:
    known_titles: dict[str, set[str]] = {}
    for entity in entities:
        entity_type = entity.type.rstrip("s").lower()
        known_titles.setdefault(entity_type, set()).add(str(entity.title).lower())

    scenes: list[TimelineScene] = []
    for entity in entities:
        if entity.type.strip().casefold() not in {"scene", "scenes"}:
            continue

        raw_day = entity.metadata.get("story_day")
        story_day = _parse_story_day(raw_day)
        warnings: list[str] = []
        if story_day is None:
            if raw_day is None or not str(raw_day).strip():
                warnings.append("Missing story day")
                display_day = "Unassigned"
            else:
                warnings.append("Invalid story day")
                display_day = str(raw_day)
        else:
            display_day = str(story_day)

        for field, label in (
            ("pov", "POV"),
            ("characters", "characters"),
            ("locations", "locations"),
        ):
            if not _has_metadata_value(entity.metadata.get(field)):
                warnings.append(f"Missing {label}")

        references = (
            ("pov", "character", "POV character"),
            ("characters", "character", "character"),
            ("locations", "location", "location"),
            ("plotlines", "plotline", "plotline"),
        )
        reported_references: set[tuple[str, str]] = set()
        for field, target_type, label in references:
            known = known_titles.get(target_type, set())
            for value in _metadata_values(entity.metadata.get(field)):
                normalized_value = value.lower()
                reference = (target_type, normalized_value)
                if normalized_value not in known and reference not in reported_references:
                    warnings.append(f"Unresolved {label}: {value}")
                    reported_references.add(reference)

        scenes.append(
            TimelineScene(
                entity=entity,
                story_day=story_day,
                display_day=display_day,
                warnings=tuple(warnings),
            )
        )

    scenes.sort(
        key=lambda scene: (
            scene.story_day is None,
            scene.story_day if scene.story_day is not None else 0,
            scene.entity.title.casefold(),
            scene.entity.path.as_posix().casefold(),
        )
    )
    assigned_days = sorted({scene.story_day for scene in scenes if scene.story_day is not None})
    gaps = tuple(
        (previous_day + 1, next_day - 1)
        for previous_day, next_day in zip(assigned_days, assigned_days[1:])
        if next_day - previous_day > 1
    )
    return TimelineReport(scenes=tuple(scenes), gaps=gaps)
