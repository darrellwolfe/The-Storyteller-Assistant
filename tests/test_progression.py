from pathlib import Path

from storyteller.engine.progression import (
    build_character_progression,
    progression_chart_values,
)
from storyteller.models.project import StoryEntity


def _entity(
    path: Path,
    entity_type: str,
    title: str,
    metadata: dict | None = None,
) -> StoryEntity:
    return StoryEntity(
        path=path,
        type=entity_type,
        title=title,
        metadata=metadata or {},
    )


def test_progression_defaults_to_simple_power_and_ability_columns(tmp_path: Path):
    character = _entity(tmp_path / "Characters" / "Mara.md", "character", "Mara")

    progression = build_character_progression(character, [character])

    assert progression.entity is None
    assert [column.label for column in progression.columns] == ["Power", "Ability"]
    assert progression.rows == ()


def test_progression_reads_custom_columns_rows_and_chart_numbers(tmp_path: Path):
    character = _entity(tmp_path / "Characters" / "Mara.md", "character", "Mara")
    progression_entity = _entity(
        tmp_path / "Progressions" / "Mara.md",
        "progression",
        "Mara Progression",
        {
            "character": "Mara",
            "progression_columns": [
                {"key": "strength", "label": "Strength", "type": "number"},
                {"key": "magic", "label": "Magic Rank", "type": "rank"},
            ],
            "progression_rows": [
                {
                    "title": "Training",
                    "story_day": "3",
                    "scene": "The Trial",
                    "reason": "Practiced for a month",
                    "values": {"strength": "15", "magic": "C"},
                },
                {
                    "title": "Awakening",
                    "story_day": "8",
                    "scene": "The Awakening",
                    "reason": "Lantern awakened",
                    "values": {"strength": "18", "magic": "B"},
                },
            ],
        },
    )

    progression = build_character_progression(
        character,
        [character, progression_entity],
    )

    assert [column.label for column in progression.columns] == [
        "Strength",
        "Magic Rank",
    ]
    assert [row.title for row in progression.rows] == ["Training", "Awakening"]
    assert progression_chart_values(progression, "strength") == (
        ("The Trial", 15.0),
        ("The Awakening", 18.0),
    )


def test_progression_rejects_another_character(tmp_path: Path):
    mara = _entity(tmp_path / "Characters" / "Mara.md", "character", "Mara")
    david = _entity(tmp_path / "Characters" / "David.md", "character", "David")
    progression_entity = _entity(
        tmp_path / "Progressions" / "David.md",
        "progression",
        "David Progression",
        {"character": "David"},
    )

    progression = build_character_progression(mara, [mara, david, progression_entity])

    assert progression.entity is None
