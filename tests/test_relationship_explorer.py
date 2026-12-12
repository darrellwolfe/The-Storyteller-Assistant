from pathlib import Path

from storyteller.engine.story_engine import StoryEngine


def test_relationship_explorer_lists_direct_links_with_distinct_roles(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")
    engine.create_entity("location", "Spokane")
    engine.create_entity("plotline", "Missing Artifact")
    scene = engine.create_entity("scene", "Arrival")
    scene.metadata.update(
        {
            "characters": ["Sarah"],
            "pov": "Sarah",
            "locations": ["Spokane"],
            "plotlines": ["Missing Artifact"],
        }
    )
    engine.save_entity(scene)

    scene_relationships = engine.relationships_for(scene)
    character_relationships = engine.relationships_for(character)

    assert {
        relationship.relation for relationship in scene_relationships
    } == {
        "features_character",
        "features_pov",
        "occurs_at",
        "uses_plotline",
    }
    assert {relationship.label for relationship in scene_relationships} == {
        "Character in scene",
        "POV character",
        "Location",
        "Plotline",
    }
    assert {
        relationship.label for relationship in character_relationships
    } == {"Appears in scene", "POV in scene"}
    assert {relationship.entity.title for relationship in scene_relationships} == {
        "Sarah",
        "Spokane",
        "Missing Artifact",
    }
    assert {
        relationship.entity.path for relationship in character_relationships
    } == {scene.path}
    engine.close()


def test_relationship_explorer_excludes_research_and_note_items(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")
    research = engine.create_entity("research", "Historical Notes")
    note = engine.create_entity("note", "Loose Thought")

    assert engine.relationships_for(research) == []
    assert engine.relationships_for(note) == []
    assert engine.relationships_for(character) == []
    engine.close()


def test_relationship_explorer_detects_character_mentions_with_apostrophe_variants(
    tmp_path: Path,
):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Ko'Akh")
    scene = engine.create_entity("scene", "Chapter 2")
    scene.body = "Markus spoke with Ko\u2019Akh beside the fire."
    scene.metadata["characters"] = []
    engine.save_entity(scene)
    engine.reindex()

    relationships = engine.relationships_for(character)

    assert len(relationships) == 1
    assert relationships[0].entity.path == scene.path
    assert relationships[0].relation == "features_character"
    assert relationships[0].label == "Appears in scene"
    engine.close()
