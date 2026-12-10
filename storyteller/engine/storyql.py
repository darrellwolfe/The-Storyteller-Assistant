from __future__ import annotations

from dataclasses import dataclass
import re

from storyteller.models.project import StoryEntity


@dataclass(frozen=True)
class StoryQuery:
    entity_type: str | None
    where: tuple[tuple[str, str], ...]
    order_by: str | None
    descending: bool
    limit: int | None


def parse_storyql(query: str) -> StoryQuery:
    text = " ".join(query.strip().split())
    select_match = re.match(
        r"(?is)^SELECT\s+(?P<type>\*|\w+)"
        r"(?:\s+WHERE\s+(?P<where>.+?))?"
        r"(?:\s+ORDER\s+BY\s+(?P<order>\w+)(?:\s+(?P<direction>ASC|DESC))?)?"
        r"(?:\s+LIMIT\s+(?P<limit>\d+))?$",
        text,
    )
    if not select_match:
        raise ValueError(
            "Use StoryQL syntax: SELECT scenes WHERE character = Sarah "
            "ORDER BY story_day ASC LIMIT 20"
        )

    selected_type = select_match.group("type").casefold()
    if selected_type == "*":
        selected_type = None
    elif selected_type.endswith("s"):
        selected_type = selected_type.rstrip("s")

    where_text = select_match.group("where")
    where: list[tuple[str, str]] = []
    if where_text:
        for match in re.finditer(
            r"(?:^|\s+AND\s+)(\w+)\s*(?:=|:)\s*(?:\"([^\"]+)\"|'([^']+)'|([\w.-]+))",
            where_text,
            re.IGNORECASE,
        ):
            field = match.group(1).casefold()
            value = next(
                (
                    item
                    for item in match.groups()[1:]
                    if item is not None
                ),
                "",
            ).strip()
            if value:
                where.append((field, value))
        if not where:
            raise ValueError("The WHERE clause has no valid field and value pairs.")

    order_by = select_match.group("order")
    if order_by:
        order_by = order_by.casefold()
    limit_text = select_match.group("limit")
    limit = int(limit_text) if limit_text else None
    return StoryQuery(
        entity_type=selected_type,
        where=tuple(where),
        order_by=order_by,
        descending=(select_match.group("direction") or "ASC").casefold() == "desc",
        limit=limit,
    )


def _entity_field(entity: StoryEntity, field: str) -> list[str]:
    normalized = field.rstrip("s").casefold()
    if normalized == "type":
        return [entity.type]
    if normalized == "title":
        return [entity.title]
    if normalized == "status":
        return [str(entity.metadata.get("status", ""))]
    if normalized in {
        "pov",
        "storyday",
        "description",
        "sceneorder",
        "timeofday",
    }:
        metadata_field = {
            "storyday": "story_day",
            "sceneorder": "scene_order",
            "timeofday": "time_of_day",
        }.get(normalized, normalized)
        value = entity.metadata.get(metadata_field)
        if isinstance(value, list):
            return [str(item) for item in value]
        return [str(value)] if value is not None else []
    metadata_field = field.rstrip("s").casefold()
    metadata_field = {
        "character": "characters",
        "location": "locations",
        "plotline": "plotlines",
    }.get(metadata_field, field.casefold())
    value = entity.metadata.get(metadata_field)
    if isinstance(value, list):
        return [str(item) for item in value]
    if value is None:
        return []
    return [str(value)]


def execute_storyql(
    query: str,
    entities: list[StoryEntity],
) -> tuple[StoryEntity, ...]:
    parsed = parse_storyql(query)
    matches: list[StoryEntity] = []
    for entity in entities:
        entity_type = entity.type.strip().casefold().rstrip("s")
        if parsed.entity_type and entity_type != parsed.entity_type.rstrip("s"):
            continue
        if all(
            any(
                actual.casefold() == expected.casefold()
                for actual in _entity_field(entity, field)
            )
            for field, expected in parsed.where
        ):
            matches.append(entity)

    if parsed.order_by:
        def order_key(entity: StoryEntity) -> tuple:
            values = _entity_field(entity, parsed.order_by)
            text = values[0].strip() if values else ""
            try:
                return (0, float(text))
            except ValueError:
                return (1, text.casefold())

        matches.sort(key=order_key, reverse=parsed.descending)
    else:
        matches.sort(
            key=lambda entity: (
                entity.title.casefold(),
                str(entity.path).casefold(),
            )
        )
    if parsed.limit is not None:
        matches = matches[: parsed.limit]
    return tuple(matches)
