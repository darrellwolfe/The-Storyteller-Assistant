from pathlib import Path

import pytest

from storyteller.ai.context import build_project_context
from storyteller.ai.models import MAX_ANALYSIS_CONTEXT_CHARACTERS
from storyteller.engine.story_engine import StoryEngine
from storyteller.ai.ollama_provider import split_analysis_context


def test_project_context_is_stable_and_includes_project_markdown(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "The train arrived at dawn."
    scene.metadata.update({"story_day": 1, "sort_order": 5})
    engine.save_entity(scene)
    character = engine.create_entity("character", "Sarah")
    character.body = "Sarah is observant."
    engine.save_entity(character)

    context = build_project_context(engine.entities, project.root)

    assert context.index("## Sarah (character)") < context.index("## Arrival (scene)")
    assert "Sarah is observant." in context
    assert "The train arrived at dawn." in context
    assert "sort_order" not in context
    assert context == build_project_context(engine.entities, project.root)
    engine.close()


def test_project_context_can_be_limited_to_scene_content(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Arrival")
    scene.body = "The train arrived at dawn."
    engine.save_entity(scene)
    character = engine.create_entity("character", "Sarah")
    character.body = "Sarah is observant."
    engine.save_entity(character)

    context = build_project_context(
        engine.entities,
        project.root,
        include_types={"scene"},
    )

    assert "Arrival (scene)" in context
    assert "The train arrived at dawn." in context
    assert "Sarah (character)" not in context
    assert "Sarah is observant." not in context
    engine.close()


def test_project_context_rejects_files_outside_project(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    external = engine.create_entity("scene", "External")
    external.path = tmp_path / "outside.md"

    with pytest.raises(ValueError, match="outside the project"):
        build_project_context([external], project.root)
    engine.close()


def test_project_context_requires_at_least_one_markdown_item(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")

    with pytest.raises(ValueError, match="no Markdown items"):
        build_project_context([], project.root)


def test_full_project_context_is_split_into_bounded_chunks():
    context = (
        "# Project story context\n"
        "## First\n"
        + ("first " * 30_000)
        + "\n## Second\n"
        + ("second " * 30_000)
    )
    chunks = split_analysis_context(context, max_characters=100_000)

    assert len(chunks) >= 2
    assert all(len(chunk) <= 100_000 for chunk in chunks)
    joined = "".join(chunks)
    assert "## First" in joined
    assert "## Second" in joined


def test_project_context_requires_narrower_scope_when_over_limit(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    scene = engine.create_entity("scene", "Long")
    scene.body = "x" * MAX_ANALYSIS_CONTEXT_CHARACTERS
    engine.save_entity(scene)

    with pytest.raises(ValueError, match="Choose the selected-item scope"):
        build_project_context(engine.entities, project.root)
    engine.close()
