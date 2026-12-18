from pathlib import Path

from storyteller.engine.plot_arcs import build_plotline_arcs
from storyteller.models.project import StoryEntity


def _entity(
    path: Path,
    entity_type: str,
    title: str,
    metadata: dict | None = None,
) -> StoryEntity:
    return StoryEntity(
        path=path,
        type=entity_type,
        title=title,
        metadata=metadata or {},
    )


def test_plotline_arc_report_builds_filterable_swimlane_data(tmp_path: Path):
    plotline = _entity(
        tmp_path / "Plotlines" / "Missing.md",
        "plotline",
        "Missing Lantern",
        {
            "arc_type": "main",
            "arc_status": "active",
            "milestones": ["Hook", "Midpoint", "Resolution"],
        },
    )
    hook = _entity(
        tmp_path / "Scenes" / "Hook.md",
        "scene",
        "Bell at Dusk",
        {
            "story_day": 1,
            "plotlines": ["Missing Lantern"],
            "plotline_beats": {"Missing Lantern": "Hook"},
        },
    )
    midpoint = _entity(
        tmp_path / "Scenes" / "Midpoint.md",
        "scene",
        "Lantern at Low Tide",
        {
            "story_day": 5,
            "plotlines": ["Missing Lantern"],
            "plotline_beats": {"Missing Lantern": "Midpoint"},
        },
    )
    unrelated = _entity(
        tmp_path / "Scenes" / "Other.md",
        "scene",
        "Other",
        {"story_day": 3, "plotlines": ["Another Arc"]},
    )

    report = build_plotline_arcs([plotline, hook, midpoint, unrelated])

    assert len(report.lanes) == 1
    lane = report.lanes[0]
    assert lane.plotline.title == "Missing Lantern"
    assert [scene.title for scene in lane.scenes] == [
        "Bell at Dusk",
        "Lantern at Low Tide",
    ]
    assert lane.beats == (
        (hook, "Hook"),
        (midpoint, "Midpoint"),
    )
    assert lane.milestones == ("Hook", "Midpoint", "Resolution")
