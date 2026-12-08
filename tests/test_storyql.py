from pathlib import Path

import pytest

from storyteller.engine.story_engine import StoryEngine
from storyteller.engine.storyql import execute_storyql, parse_storyql


def test_storyql_filters_scenes_by_metadata_and_orders_by_story_day(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene_one = engine.create_entity("scene", "Arrival")
    scene_one.metadata.update(
        {
            "story_day": 3,
            "characters": ["Mara"],
            "plotlines": ["Lantern"],
        }
    )
    scene_one.body = "Third."
    engine.save_entity(scene_one)
    scene_two = engine.create_entity("scene", "Bell")
    scene_two.metadata.update(
        {
            "story_day": 1,
            "characters": ["Mara"],
            "plotlines": ["Lantern"],
        }
    )
    engine.save_entity(scene_two)

    matches = execute_storyql(
        'SELECT scenes WHERE character = Mara AND plotline = "Lantern" '
        "ORDER BY story_day ASC",
        engine.entities,
    )

    assert [entity.title for entity in matches] == ["Bell", "Arrival"]
    engine.close()


def test_storyql_limit_and_star_selection(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    engine.create_entity("character", "Mara")
    engine.create_entity("scene", "Bell")

    matches = execute_storyql("SELECT * LIMIT 1", engine.entities)

    assert len(matches) == 1
    engine.close()


def test_storyql_rejects_invalid_query():
    with pytest.raises(ValueError):
        parse_storyql("show me scenes")
