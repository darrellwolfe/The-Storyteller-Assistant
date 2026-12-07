from pathlib import Path

from storyteller.engine.story_engine import StoryEngine
from storyteller.models.project import StoryEntity


def test_create_and_reindex_project(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)

    scene = engine.create_entity("scene", "Arrival")
    assert scene.path.is_file()
    entities = engine.reindex()

    assert len(entities) == 1
    assert entities[0].title == "Arrival"
    assert entities[0].type == "scene"
    engine.close()


def test_create_entity_routes_each_builtin_type_to_its_folder(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)

    for folder, entity_type in project.directories.items():
        entity = engine.create_entity(entity_type, f"Sample {entity_type}")
        assert entity.path.parent == project.root / folder
        assert entity.type == entity_type
    engine.close()


def test_reclassify_entity_moves_it_to_the_matching_folder(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    entity = engine.create_entity("inbox", "Unsorted Note")
    entity.body = "Keep this note."

    engine.reclassify_entity(entity, "research")

    assert entity.path == project.root / "Research" / "Unsorted Note.md"
    saved = engine.parser.parse(entity.path)
    assert saved.type == "research"
    assert saved.body == "Keep this note."
    engine.close()


def test_save_round_trip_preserves_metadata_and_body(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    entity = engine.create_entity("scene", "Arrival")
    entity.body = "A train arrived beneath the stars."
    entity.metadata.update(
        {
            "pov": "Sarah",
            "story_day": "14",
            "characters": ["Sarah", "David"],
            "locations": ["Spokane"],
            "plotlines": ["Missing Artifact"],
        }
    )

    engine.save_entity(entity)
    reopened = engine.parser.parse(entity.path)

    assert reopened.body == "A train arrived beneath the stars."
    assert reopened.metadata["pov"] == "Sarah"
    assert reopened.metadata["characters"] == ["Sarah", "David"]
    assert reopened.metadata["story_day"] == "14"
    engine.close()


def test_search_finds_body_and_metadata(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    entity = engine.create_entity("scene", "Arrival")
    entity.body = "Sarah stepped from the train."
    entity.metadata["locations"] = ["Spokane"]
    engine.save_entity(entity)

    assert len(engine.search("train")) == 1
    assert len(engine.search("spokane")) == 1
    engine.close()


def test_external_markdown_file_is_discovered(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    external = project.root / "Scenes" / "Outside Edit.md"
    external.write_text(
        "---\n"
        "type: scene\n"
        "title: Outside Edit\n"
        "status: revision\n"
        "---\n"
        "Edited outside the application.\n",
        encoding="utf-8",
    )

    entities = engine.reindex()

    assert any(entity.title == "Outside Edit" for entity in entities)
    assert any(entity.metadata["status"] == "revision" for entity in entities)
    engine.close()


def test_relationships_are_generated_by_title(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")
    scene = engine.create_entity("scene", "Arrival")
    scene.metadata["characters"] = ["Sarah"]
    engine.save_entity(scene)
    engine.reindex()

    assert character.path.exists()
    assert scene.path.exists()
    neighbors = engine.graph.neighbors(scene.path)
    assert str(character.path) in neighbors
    engine.close()


def test_custom_folders_and_moves_keep_files_in_project(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    entity = engine.create_entity("scene", "Arrival")
    folder = engine.create_folder(project.root, "Worldbuilding")
    nested = engine.create_folder(folder, "North")
    existing = engine.create_entity("scene", "Existing", directory="Worldbuilding/North")

    moved = engine.move_entity(entity, nested)

    assert moved.path == nested / "Arrival.md"
    assert moved.path.is_file()
    assert not (project.root / "Scenes" / "Arrival.md").exists()
    assert engine.parser.parse(existing.path).metadata["sort_order"] == 0
    assert engine.parser.parse(moved.path).metadata["sort_order"] == 1
    assert engine.reindex()[0].path == moved.path
    engine.close()


def test_non_markdown_project_files_can_be_moved(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    folder = engine.create_folder(project.root / "Assets", "Images")
    source = project.root / "cover.png"
    source.write_bytes(b"image-data")

    moved = engine.move_file(source, folder)

    assert moved == folder / "cover.png"
    assert moved.read_bytes() == b"image-data"
    engine.close()


def test_reorder_persists_manual_order_in_markdown(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    first = engine.create_entity("scene", "First")
    second = engine.create_entity("scene", "Second")
    third = engine.create_entity("scene", "Third")

    engine.reorder_entities(
        project.root / "Scenes",
        [third.path, first.path, second.path],
    )

    assert engine.parser.parse(third.path).metadata["sort_order"] == 0
    assert engine.parser.parse(first.path).metadata["sort_order"] == 1
    assert engine.parser.parse(second.path).metadata["sort_order"] == 2
    engine.close()


def test_folder_creation_rejects_paths_outside_project(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)

    try:
        engine.create_folder(project.root, "..")
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid folder name was accepted")

    try:
        engine.create_folder(tmp_path, "Outside")
    except ValueError:
        pass
    else:
        raise AssertionError("Folder outside the project was accepted")
    engine.close()
