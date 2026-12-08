from pathlib import Path

import pytest

from storyteller.engine.character_dashboard import build_character_dashboard
from storyteller.models.project import StoryEntity


def _entity(
    path: Path,
    entity_type: str,
    title: str,
    metadata: dict | None = None,
    body: str = "",
) -> StoryEntity:
    return StoryEntity(
        path=path,
        type=entity_type,
        title=title,
        body=body,
        metadata=metadata or {},
    )


def test_character_dashboard_derives_appearances_locations_and_plotlines(tmp_path: Path):
    character = _entity(
        tmp_path / "Characters" / "Sarah.md",
        "character",
        "Sarah",
        {"description": "A careful observer."},
        "Sarah's authored biography.",
    )
    scenes = [
        _entity(
            tmp_path / "Scenes" / "Arrival.md",
            "scene",
            "Arrival",
            {
                "story_day": 4,
                "characters": ["Sarah"],
                "pov": "David",
                "locations": ["Spokane"],
                "plotlines": ["Missing Artifact"],
            },
        ),
        _entity(
            tmp_path / "Scenes" / "Departure.md",
            "scene",
            "Departure",
            {
                "story_day": 2,
                "characters": ["David"],
                "pov": "sArAh",
                "locations": ["Spokane", "Station"],
                "plotlines": ["Missing Artifact", "Journey"],
            },
        ),
        _entity(
            tmp_path / "Scenes" / "Other.md",
            "scene",
            "Other",
            {"characters": ["David"], "locations": ["Elsewhere"]},
        ),
    ]
    before = [dict(scene.metadata) for scene in scenes]

    dashboard = build_character_dashboard(character, [character, *scenes])

    assert [item.scene.title for item in dashboard.appearances] == ["Departure", "Arrival"]
    assert [item.role for item in dashboard.appearances] == ["POV", "Character"]
    assert dashboard.locations == ("Spokane", "Station")
    assert dashboard.plotlines == ("Journey", "Missing Artifact")
    assert [dict(scene.metadata) for scene in scenes] == before
    assert character.body == "Sarah's authored biography."
    assert character.metadata["description"] == "A careful observer."


def test_character_dashboard_rejects_non_character_entities(tmp_path: Path):
    scene = _entity(tmp_path / "scene.md", "scene", "Arrival")

    with pytest.raises(ValueError, match="requires a character"):
        build_character_dashboard(scene, [scene])


def test_character_dashboard_includes_exact_name_mentions_in_scene_prose(
    tmp_path: Path,
):
    character = _entity(
        tmp_path / "Characters" / "Ana.md",
        "character",
        "Ana",
    )
    scenes = [
        _entity(
            tmp_path / "Scenes" / "Cafe.md",
            "scene",
            "Cafe",
            {
                "story_day": 2,
                "locations": ["Cafe"],
                "plotlines": ["Morning"],
            },
            "ANA entered just before closing.",
        ),
        _entity(
            tmp_path / "Scenes" / "Research Note.md",
            "scene",
            "Research Note",
            {"story_day": 1},
            "The anatomical sketch was unrelated to Ana-Marie.",
        ),
    ]

    dashboard = build_character_dashboard(character, [character, *scenes])

    assert [item.scene.title for item in dashboard.appearances] == ["Cafe"]
    assert dashboard.appearances[0].role == "Mentioned in text"
    assert dashboard.locations == ("Cafe",)
    assert dashboard.plotlines == ("Morning",)
