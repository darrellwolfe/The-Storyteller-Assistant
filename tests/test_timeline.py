from pathlib import Path

from storyteller.engine.story_engine import StoryEngine
from storyteller.engine.timeline import build_timeline
from storyteller.models.project import StoryEntity


def _scene(path: str, title: str, **metadata) -> StoryEntity:
    return StoryEntity(
        path=Path(path),
        type="scene",
        title=title,
        metadata=metadata,
    )


def test_timeline_sorts_assigned_days_before_unassigned(tmp_path: Path):
    scenes = [
        _scene(str(tmp_path / "later.md"), "Later", story_day=8),
        _scene(str(tmp_path / "unassigned.md"), "Unassigned"),
        _scene(str(tmp_path / "earlier.md"), "Earlier", story_day="2"),
    ]

    report = build_timeline(scenes)

    assert [scene.entity.title for scene in report.scenes] == [
        "Earlier",
        "Later",
        "Unassigned",
    ]
    assert report.gaps == ((3, 7),)


def test_timeline_reports_missing_and_invalid_metadata(tmp_path: Path):
    scenes = [
        _scene(
            str(tmp_path / "missing.md"),
            "Missing",
            story_day=None,
            pov="",
            characters=[],
            locations=[],
        ),
        _scene(
            str(tmp_path / "invalid.md"),
            "Invalid",
            story_day="next week",
            pov="Sarah",
            characters=["Sarah"],
            locations=["Spokane"],
        ),
    ]

    report = build_timeline(scenes)
    warnings = {scene.entity.title: scene.warnings for scene in report.scenes}

    assert "Missing story day" in warnings["Missing"]
    assert "Missing POV" in warnings["Missing"]
    assert "Missing characters" in warnings["Missing"]
    assert "Missing locations" in warnings["Missing"]
    assert "Invalid story day" in warnings["Invalid"]


def test_timeline_ignores_non_scenes_and_allows_multiple_scenes_per_day(tmp_path: Path):
    scenes = [
        _scene(str(tmp_path / "b.md"), "B", story_day=4),
        _scene(str(tmp_path / "a.md"), "A", story_day=4),
        StoryEntity(
            path=tmp_path / "character.md",
            type="character",
            title="Sarah",
            metadata={"story_day": 4},
        ),
    ]

    report = build_timeline(scenes)

    assert [scene.entity.title for scene in report.scenes] == ["A", "B"]
    assert report.gaps == ()


def test_timeline_accepts_decimals_time_and_scene_order(tmp_path: Path):
    scenes = [
        _scene(
            str(tmp_path / "late.md"),
            "Late",
            story_day="1.5",
            time_of_day="18:00",
            scene_order=2,
        ),
        _scene(
            str(tmp_path / "morning.md"),
            "Morning",
            story_day=1,
            time_of_day="08:30",
            scene_order=1,
        ),
        _scene(
            str(tmp_path / "afternoon.md"),
            "Afternoon",
            story_day=1.5,
            time_of_day="14:00",
            scene_order=1,
        ),
    ]

    report = build_timeline(scenes)

    assert [scene.entity.title for scene in report.scenes] == [
        "Morning",
        "Afternoon",
        "Late",
    ]
    assert report.scenes[1].display_day == "1.5"
    assert report.scenes[1].time_of_day == "14:00"
    assert report.scenes[1].scene_order == 1


def test_timeline_reports_unresolved_entity_references_case_insensitively(tmp_path: Path):
    scene = _scene(
        str(tmp_path / "scene.md"),
        "Arrival",
        story_day=1,
        pov="Missing POV",
        characters=["sarah", "Missing character"],
        locations=["Missing location"],
        plotlines=["Missing plotline"],
    )
    known_character = StoryEntity(
        path=tmp_path / "sarah.md",
        type="character",
        title="Sarah",
    )

    report = build_timeline([scene, known_character])

    assert report.scenes[0].warnings == (
        "Unresolved POV character: Missing POV",
        "Unresolved character: Missing character",
        "Unresolved location: Missing location",
        "Unresolved plotline: Missing plotline",
    )


def test_engine_timeline_uses_reindexed_markdown(tmp_path: Path):
    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    first = engine.create_entity("scene", "First")
    first.metadata["story_day"] = 1
    engine.save_entity(first)
    second = engine.create_entity("scene", "Third")
    second.metadata["story_day"] = 3
    engine.save_entity(second)

    report = engine.timeline()

    assert [scene.entity.title for scene in report.scenes] == ["First", "Third"]
    assert report.gaps == ((2, 2),)
    engine.close()
