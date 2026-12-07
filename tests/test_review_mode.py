from pathlib import Path

import pytest

from storyteller.engine.story_engine import StoryEngine


def test_review_notes_are_durable_separate_markdown_files(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "The original scene."
    engine.save_entity(scene)

    saved = engine.save_review_notes(scene, "Check the scene's timeline.")
    engine.reindex()
    loaded = engine.review_notes_for(scene)

    assert saved.notes_path == loaded.notes_path
    assert loaded.text == "Check the scene's timeline."
    assert loaded.notes_path.suffix == ".md"
    assert ".storyteller" in loaded.notes_path.parts
    assert engine.parser.parse(scene.path).body == "The original scene."
    assert all(entity.type != "review_note" for entity in engine.entities)
    engine.close()


def test_review_notes_reject_non_scenes_and_paths_outside_project(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")

    with pytest.raises(ValueError, match="only be attached to a scene"):
        engine.save_review_notes(character, "Character note")

    scene = engine.create_entity("scene", "Outside")
    scene.path = tmp_path / "outside.md"
    with pytest.raises(ValueError, match="inside the open project"):
        engine.save_review_notes(scene, "Unsafe note")
    engine.close()
