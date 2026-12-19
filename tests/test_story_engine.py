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
def test_magic_system_is_a_builtin_type_routed_to_its_folder(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)

    magic = engine.create_entity("magic system", "The Aether")

    assert magic.type == "magic system"
    assert magic.path == project.root / "Magic Systems" / "The Aether.md"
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


def test_note_reclassifies_to_notes_without_using_custom_subfolders(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    project.directories["My Drafts"] = "customfolder"
    engine = StoryEngine(project)

    entity = engine.create_entity("scene", "Move Me")
    engine.reclassify_entity(entity, "note")

    assert entity.path == project.root / "Notes" / "Move Me.md"
    assert entity.type == "note"

    nested = project.root / "My Drafts" / "Loose.md"
    nested.parent.mkdir(parents=True)
    nested.write_text("---\ntitle: Loose\n---\nText stays here.", encoding="utf-8")
    engine.reindex()
    loose = next(item for item in engine.entities if item.path == nested)
    assert loose.type == "note"
    assert loose.path == nested
    engine.close()


def test_multiple_entities_can_be_reclassified_in_a_batch(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    first = engine.create_entity("scene", "First")
    second = engine.create_entity("scene", "Second")

    engine.reclassify_entity(first, "research")
    engine.reclassify_entity(second, "research")

    assert first.path == project.root / "Research" / "First.md"
    assert second.path == project.root / "Research" / "Second.md"
    assert engine.parser.parse(first.path).type == "research"
    assert engine.parser.parse(second.path).type == "research"
    engine.close()


def test_create_entity_defaults_to_note(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)

    entity = engine.create_entity(title="Loose thought")

    assert entity.type == "note"
    assert entity.path == project.root / "Notes" / "Loose thought.md"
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


def test_nested_markdown_infers_type_from_configured_top_level_folder(
    tmp_path: Path,
):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    nested_location = (
        project.root / "Locations" / "Dawn Harbor" / "Market Square.md"
    )
    nested_location.parent.mkdir(parents=True)
    nested_location.write_text(
        "A crowded market beside the harbor.\n",
        encoding="utf-8",
    )

    entities = engine.reindex()

    location = next(item for item in entities if item.path == nested_location)
    assert location.type == "location"
    assert location.title == "Market Square"
    engine.close()


def test_explicit_markdown_type_wins_over_containing_folder(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    nested_note = project.root / "Locations" / "Research.md"
    nested_note.write_text(
        "---\ntype: ' research '\ntitle: Harbor Notes\n---\n",
        encoding="utf-8",
    )

    entities = engine.reindex()

    note = next(item for item in entities if item.path == nested_note)
    assert note.type == "research"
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


def test_move_and_rename_folder(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    top = engine.create_folder(project.root, "Worldbuilding")
    child = engine.create_folder(top, "Old Name")

    renamed = engine.rename_folder(child, "Regions")
    moved = engine.move_folder(renamed, project.root)

    assert renamed.name == "Regions"
    assert moved == project.root / "Regions"
    assert moved.is_dir()
    engine.close()


def test_copy_and_delete_project_items(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    folder = engine.create_folder(project.root, "Worldbuilding")
    scene = engine.create_entity("scene", "Arrival")

    copied_folder = engine.copy_project_item(folder)
    copied_scene = engine.copy_project_item(scene.path)

    assert copied_folder == project.root / "Worldbuilding Copy"
    assert copied_folder.is_dir()
    assert copied_scene == project.root / "Scenes" / "Arrival Copy.md"
    assert copied_scene.is_file()

    engine.delete_project_item(copied_folder)
    engine.delete_project_item(copied_scene)

    assert not copied_folder.exists()
    assert not copied_scene.exists()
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


def test_create_starter_project_populates_guided_example(tmp_path: Path):
    project = StoryEngine.create_starter_project(
        tmp_path / "Starter Novel",
        name="Starter Novel",
    )
    engine = StoryEngine(project)
    engine.reindex()

    titles = {entity.title for entity in engine.entities}
    assert "Mara" in titles
    assert "Dawn Harbor" in titles
    assert "The Missing Lantern" in titles
    assert "The Bell at Dusk" in titles
    assert "Lanterns at Low Tide" in titles
    assert "Mara Progression" in titles
    progression = next(
        entity for entity in engine.entities if entity.title == "Mara Progression"
    )
    assert progression.metadata["character"] == "Mara"
    assert progression.metadata["progression_rows"][0]["values"]["power"] == "C"
    engine.close()


def test_project_backup_restore_preserves_markdown_and_review_notes(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "Before backup."
    engine.save_entity(scene)
    engine.save_review_notes(scene, "Remember the bell.")

    backup = engine.create_backup(tmp_path / "Backups")
    assert backup.is_file()

    scene.body = "After accidental edit."
    engine.save_entity(scene)
    engine.save_review_notes(scene, "Changed notes.")

    safety_backup = engine.restore_backup(backup)
    assert safety_backup.is_file()
    restored = engine.parser.parse(scene.path)
    assert restored.body == "Before backup."
    assert engine.review_notes_for(restored).text == "Remember the bell."
    engine.close()


def test_restore_rejects_archive_without_project_config(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    archive = tmp_path / "invalid.zip"
    import zipfile

    with zipfile.ZipFile(archive, "w") as package:
        package.writestr("Scenes/Arrival.md", "No project config.")

    try:
        engine.restore_backup(archive)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid archive was accepted")
    engine.close()


def test_author_metadata_round_trips_and_marks_saved_entities(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    engine.set_author_name("Darrell")
    scene = engine.create_entity("scene", "Arrival")

    saved = engine.parser.parse(scene.path)
    assert saved.metadata["last_edited_by"] == "Darrell"
    assert str(saved.metadata["last_edited_at"]).endswith("Z")

    reopened = StoryEngine.open_project(project.root)
    assert reopened.author_name == "Darrell"
    engine.close()
