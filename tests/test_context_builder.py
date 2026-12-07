from pathlib import Path

from storyteller.engine.story_engine import StoryEngine


def test_context_bundle_includes_selected_and_directly_related_markdown(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")
    character.body = "Sarah's biography."
    character.metadata["description"] = "A careful observer."
    engine.save_entity(character)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "Sarah stepped from the train."
    scene.metadata.update(
        {
            "pov": "Sarah",
            "story_day": 14,
            "characters": ["Sarah"],
            "locations": ["Spokane"],
            "plotlines": ["Missing Artifact"],
            "sort_order": 3,
        }
    )
    engine.save_entity(scene)

    bundle = engine.build_context(scene)

    assert {entity.title for entity in bundle.entities} == {"Arrival", "Sarah"}
    assert "Sarah stepped from the train." in bundle.text
    assert "Sarah's biography." in bundle.text
    assert "A careful observer." in bundle.text
    assert "Character in scene; POV character" in bundle.text
    assert "sort_order" not in bundle.text
    assert bundle.text == engine.build_context(scene).text
    assert scene.body == "Sarah stepped from the train."
    assert character.body == "Sarah's biography."
    engine.close()


def test_context_bundle_options_exclude_related_items_and_body_text(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    engine.create_entity("character", "Sarah")
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "Private draft text."
    scene.metadata["characters"] = ["Sarah"]
    engine.save_entity(scene)

    bundle = engine.build_context(scene, include_related=False, include_body=False)

    assert [entity.title for entity in bundle.entities] == ["Arrival"]
    assert "### Sarah (character)" not in bundle.text
    assert "Private draft text." not in bundle.text
    assert "Metadata:" in bundle.text
    engine.close()
