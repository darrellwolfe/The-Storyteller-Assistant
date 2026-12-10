from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class TimelineScene:
    entity: StoryEntity
    story_day: float | None
    display_day: str
    time_of_day: str
    scene_order: int | None
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class TimelineReport:
    scenes: tuple[TimelineScene, ...]
    gaps: tuple[tuple[float, float], ...]


def _parse_story_day(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value >= 1 else None
    if isinstance(value, float):
        return value if math.isfinite(value) and value >= 1 else None
    if isinstance(value, str):
        text = value.strip()
        try:
            number = float(text)
        except ValueError:
            return None
        if math.isfinite(number) and number >= 1:
            return number
    return None


def _format_story_day(value: float) -> str:
    if value.is_integer():
        return str(int(value))
    return f"{value:g}"


def _parse_scene_order(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return number if number >= 1 else None


def _parse_time_of_day(value: Any) -> tuple[str, int | None]:
    text = str(value).strip() if value is not None else ""
    if not text:
        return "", None
    match = re.fullmatch(r"(?:([01]\d|2[0-3]):([0-5]\d))", text)
    if not match:
        return text, None
    return text, int(match.group(1)) * 60 + int(match.group(2))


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
            display_day = _format_story_day(story_day)

        raw_time = entity.metadata.get("time_of_day")
        time_of_day, time_minutes = _parse_time_of_day(raw_time)
        if raw_time is not None and str(raw_time).strip() and time_minutes is None:
            warnings.append("Invalid time of day")

        scene_order = _parse_scene_order(entity.metadata.get("scene_order"))
        if (
            entity.metadata.get("scene_order") is not None
            and str(entity.metadata.get("scene_order")).strip()
            and scene_order is None
        ):
            warnings.append("Invalid scene order")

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
                time_of_day=time_of_day,
                scene_order=scene_order,
                warnings=tuple(warnings),
            )
        )

    scenes.sort(
        key=lambda scene: (
            scene.story_day is None,
            scene.story_day if scene.story_day is not None else 0,
            _parse_time_of_day(scene.entity.metadata.get("time_of_day"))[1]
            if _parse_time_of_day(scene.entity.metadata.get("time_of_day"))[1] is not None
            else 24 * 60,
            scene.scene_order if scene.scene_order is not None else 10**9,
            scene.entity.title.casefold(),
            scene.entity.path.as_posix().casefold(),
        )
    )
    assigned_days = sorted(
        {scene.story_day for scene in scenes if scene.story_day is not None}
    )
    gaps = tuple(
        (previous_day + 1, next_day - 1)
        for previous_day, next_day in zip(assigned_days, assigned_days[1:])
        if previous_day.is_integer()
        and next_day.is_integer()
        and next_day - previous_day > 1
    )
    return TimelineReport(scenes=tuple(scenes), gaps=gaps)
