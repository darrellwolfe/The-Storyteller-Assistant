from pathlib import Path

from storyteller.engine.statistics import (
    calculate_manuscript_statistics,
    calculate_text_statistics,
)
from storyteller.engine.story_engine import StoryEngine
from storyteller.models.project import StoryEntity
from storyteller.engine.manuscript import assemble_markdown


def test_text_statistics_reports_scene_metrics():
    statistics = calculate_text_statistics(
        "Sarah stood at dawn.\n\nDavid watched. Sarah smiled."
    )

    assert statistics.word_count == 8
    assert statistics.character_count > 0
    assert statistics.character_count_without_whitespace < statistics.character_count
    assert statistics.paragraph_count == 2
    assert statistics.sentence_count == 3
    assert statistics.average_paragraph_length == 4.0
    assert statistics.average_sentence_length > 0
    assert ("sarah", 2) in statistics.common_words
    assert statistics.reading_time_minutes > 0


def test_manuscript_statistics_aggregate_scenes_and_project_target(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    first = engine.create_entity("scene", "First")
    first.body = "One two three."
    first.metadata["story_day"] = 1
    engine.save_entity(first)
    second = engine.create_entity("scene", "Second")
    second.body = "Four five."
    second.metadata["story_day"] = 2
    engine.save_entity(second)
    engine.set_target_word_count(10)

    statistics = engine.manuscript_statistics()

    assert statistics.scene_count == 2
    assert statistics.word_count == 5
    assert statistics.target_word_count == 10
    assert statistics.remaining_word_count == 5
    assert statistics.completion_percentage == 50.0
    engine.close()


def test_project_target_round_trips_in_project_configuration(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    engine.set_target_word_count(75000)
    engine.close()

    reopened = StoryEngine.open_project(project.root)
    assert reopened.target_word_count == 75000


def test_import_and_export_use_the_liquid_courage_example(tmp_path: Path):
    example = Path(__file__).parent / "Liquid Courage.md"
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)

    imported = engine.import_file(example, entity_type="scene")

    assert imported.title == "Liquid Courage"
    assert "The potion tasted like pennies" in imported.body
    assert "potion" in imported.body

    markdown = tmp_path / "Manuscript.md"
    engine.export_entities(
        markdown,
        [imported],
        title="Liquid Courage",
        copyright_text="Copyright Test",
        dedication="For the readers.",
    )
    exported = markdown.read_text(encoding="utf-8")
    assert "# Liquid Courage" in exported
    assert "Copyright Test" in exported
    assert "# Dedication" in exported
    assert "The potion tasted like pennies" in exported

    docx = tmp_path / "Manuscript.docx"
    engine.export_entities(
        docx,
        [imported],
        title="Liquid Courage",
        copyright_text="Copyright Test",
        dedication="For the readers.",
    )
    assert docx.is_file()
    assert docx.stat().st_size > 0
    engine.close()


def test_manuscript_markdown_uses_front_pages_and_story_order():
    first = StoryEntity(
        path=Path("Scenes/First.md"),
        type="scene",
        title="First",
        body="First scene.",
        metadata={"story_day": 2},
    )
    second = StoryEntity(
        path=Path("Scenes/Second.md"),
        type="scene",
        title="Second",
        body="Second scene.",
        metadata={"story_day": 1},
    )

    manuscript = assemble_markdown(
        [first, second],
        title="Test Novel",
        copyright_text="Copyright Test",
        dedication="For Test.",
    )

    assert manuscript.index("# Test Novel") < manuscript.index("Copyright Test")
    assert manuscript.index("Copyright Test") < manuscript.index("# Dedication")
    assert manuscript.index("# Second") < manuscript.index("# First")


def test_manuscript_uses_decimal_day_time_and_scene_order():
    late = StoryEntity(
        path=Path("Scenes/Late.md"),
        type="scene",
        title="Late",
        body="Late.",
        metadata={"story_day": 1.5, "time_of_day": "18:00", "scene_order": 2},
    )
    morning = StoryEntity(
        path=Path("Scenes/Morning.md"),
        type="scene",
        title="Morning",
        body="Morning.",
        metadata={"story_day": 1.5, "time_of_day": "08:00", "scene_order": 1},
    )

    manuscript = assemble_markdown([late, morning])

    assert manuscript.index("# Morning") < manuscript.index("# Late")
