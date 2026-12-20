from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class ProgressionColumn:
    key: str
    label: str
    value_type: str = "text"


@dataclass(frozen=True)
class ProgressionRow:
    title: str
    story_day: str
    scene: str
    reason: str
    values: dict[str, str]


@dataclass(frozen=True)
class CharacterProgression:
    character: StoryEntity
    entity: StoryEntity | None
    columns: tuple[ProgressionColumn, ...]
    rows: tuple[ProgressionRow, ...]


def _text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _column_key(label: str, existing_keys: set[str]) -> str:
    key = re.sub(r"[^a-z0-9]+", "_", label.strip().lower()).strip("_")
    key = key or "column"
    original = key
    suffix = 2
    while key in existing_keys:
        key = f"{original}_{suffix}"
        suffix += 1
    return key


def default_progression_columns() -> tuple[ProgressionColumn, ...]:
    return (
        ProgressionColumn("character", "Character", "text"),
        ProgressionColumn("power", "Power", "rank"),
        ProgressionColumn("ability", "Ability", "text"),
    )


def build_character_progression(
    character: StoryEntity,
    entities: list[StoryEntity],
) -> CharacterProgression:
    character_name = character.title.strip().casefold()
    progression_entities = [
        entity
        for entity in entities
        if entity.type.strip().casefold().rstrip("s") == "progression"
        and _text(entity.metadata.get("character")).casefold() == character_name
    ]
    entity = sorted(
        progression_entities,
        key=lambda item: (item.title.casefold(), item.path.as_posix().casefold()),
    )[0] if progression_entities else None

    if entity is None:
        columns = default_progression_columns()
        blank_rows = tuple(
            ProgressionRow(
                title="",
                story_day="",
                scene="",
                reason="",
                values={column.key: "" for column in columns},
            )
            for _ in range(10)
        )
        return CharacterProgression(character, None, columns, blank_rows)

    raw_columns = entity.metadata.get("progression_columns")
    columns: list[ProgressionColumn] = []
    existing_keys: set[str] = set()
    if isinstance(raw_columns, list):
        for raw in raw_columns:
            if not isinstance(raw, dict):
                continue
            label = _text(raw.get("label"))
            if not label:
                continue
            key = _text(raw.get("key")) or _column_key(label, existing_keys)
            if key in existing_keys:
                key = _column_key(label, existing_keys)
            existing_keys.add(key)
            value_type = _text(raw.get("type")).lower()
            if value_type not in {"text", "number", "rank", "date", "scene"}:
                value_type = "text"
            columns.append(ProgressionColumn(key, label, value_type))
    if not columns:
        columns = list(default_progression_columns())

    rows: list[ProgressionRow] = []
    raw_rows = entity.metadata.get("progression_rows")
    if isinstance(raw_rows, list):
        for index, raw in enumerate(raw_rows):
            if not isinstance(raw, dict):
                continue
            values = {
                column.key: _text(raw.get("values", {}).get(column.key))
                if isinstance(raw.get("values"), dict)
                else _text(raw.get(column.key))
                for column in columns
            }
            rows.append(
                ProgressionRow(
                    title=_text(raw.get("title")) or f"Progression {index + 1}",
                    story_day=_text(raw.get("story_day")),
                    scene=_text(raw.get("scene")),
                    reason=_text(raw.get("reason")),
                    values=values,
                )
            )
    rows.sort(
        key=lambda row: (
            row.story_day == "",
            _story_day_sort(row.story_day),
            row.title.casefold(),
        )
    )
    return CharacterProgression(character, entity, tuple(columns), tuple(rows))


def _story_day_sort(value: str) -> float:
    try:
        number = float(value)
        if number >= 0:
            return number
    except (TypeError, ValueError):
        pass
    return 10**9


def progression_chart_values(
    progression: CharacterProgression,
    column_key: str,
) -> tuple[tuple[str, float], ...]:
    column = next(
        (item for item in progression.columns if item.key == column_key),
        None,
    )
    if column is None:
        return ()
    values: list[tuple[str, float]] = []
    for row in progression.rows:
        raw = row.values.get(column_key, "").strip()
        try:
            number = float(raw)
        except (TypeError, ValueError):
            continue
        label = row.scene or row.story_day or row.title
        values.append((label, number))
    return tuple(values)
