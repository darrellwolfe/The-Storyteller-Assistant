from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from storyteller.engine.timeline import build_timeline
from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class PlotlineLane:
    plotline: StoryEntity
    scenes: tuple[StoryEntity, ...]
    beats: tuple[tuple[StoryEntity, str], ...]
    milestones: tuple[str, ...]


@dataclass(frozen=True)
class PlotlineArcReport:
    lanes: tuple[PlotlineLane, ...]
    milestone_names: tuple[str, ...]


def _values(value: Any) -> list[str]:
    if isinstance(value, (list, tuple, set)):
        return [
            str(item).strip()
            for item in value
            if item is not None and str(item).strip()
        ]
    if value is None:
        return []
    text = str(value).strip()
    return [text] if text else []


def build_plotline_arcs(
    entities: list[StoryEntity],
) -> PlotlineArcReport:
    plotlines = sorted(
        (
            entity
            for entity in entities
            if entity.type.strip().casefold().rstrip("s") == "plotline"
        ),
        key=lambda entity: (entity.title.casefold(), entity.path.as_posix().casefold()),
    )
    timeline = build_timeline(entities)
    milestone_names: dict[str, str] = {}
    lanes: list[PlotlineLane] = []

    for plotline in plotlines:
        plotline_name = plotline.title.strip().casefold()
        scenes: list[StoryEntity] = []
        beats: list[tuple[StoryEntity, str]] = []
        for timeline_scene in timeline.scenes:
            scene = timeline_scene.entity
            scene_plotlines = [
                name.casefold()
                for name in _values(scene.metadata.get("plotlines"))
            ]
            if plotline_name not in scene_plotlines:
                continue
            scenes.append(scene)
            raw_beats = scene.metadata.get("plotline_beats")
            beat_name = ""
            if isinstance(raw_beats, dict):
                beat_name = str(
                    raw_beats.get(plotline.title)
                    or raw_beats.get(plotline.title.casefold())
                    or ""
                ).strip()
            if beat_name:
                beats.append((scene, beat_name))
                milestone_names.setdefault(beat_name.casefold(), beat_name)

        configured = plotline.metadata.get("milestones")
        milestones = tuple(_values(configured))
        for milestone in milestones:
            milestone_names.setdefault(milestone.casefold(), milestone)
        lanes.append(
            PlotlineLane(
                plotline=plotline,
                scenes=tuple(scenes),
                beats=tuple(beats),
                milestones=milestones,
            )
        )

    return PlotlineArcReport(
        lanes=tuple(lanes),
        milestone_names=tuple(sorted(milestone_names.values(), key=str.casefold)),
    )
