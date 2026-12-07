from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


CATALOG_PATH = Path(__file__).with_name("library.json")
STARTER_ARTICLES_PATH = Path(__file__).with_name("starter_articles.json")
TOPIC_FOLDER_NAMES = {
    "Character archetypes": "Character Archetypes",
    "Character arcs": "Character Arcs",
    "Genre conventions": "Genre Conventions",
    "Genres and subgenres": "Genres and Subgenres",
    "Magic systems": "Magic Systems",
    "Story archetypes": "Plot Arc Types",
    "Writing techniques": "Writing Techniques",
}


@dataclass(frozen=True)
class WikiArticle:
    id: str
    title: str
    topic: str
    section: str
    description: str
    source: str


def article_folder(article: WikiArticle) -> str:
    if article.topic == "Genre conventions" and article.section == "Race Species":
        return "Fantasy Characters"
    return TOPIC_FOLDER_NAMES.get(article.topic, article.topic)


def _read_catalog(catalog_path: Path) -> list[dict[str, object]]:
    try:
        payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not load the Wiki catalog at {catalog_path}: {error}") from error
    if not isinstance(payload, list):
        raise ValueError(f"Wiki catalog must contain a list of articles: {catalog_path}")
    return payload


def load_articles(
    catalog_path: Path = CATALOG_PATH,
    starter_path: Path = STARTER_ARTICLES_PATH,
) -> list[WikiArticle]:
    records = [*_read_catalog(catalog_path), *_read_catalog(starter_path)]
    articles: list[WikiArticle] = []
    seen_ids: set[str] = set()
    required_fields = {"id", "title", "topic", "section", "description", "source"}
    for index, value in enumerate(records):
        if not isinstance(value, dict) or set(value) != required_fields:
            raise ValueError(f"Invalid Wiki article at index {index}")
        article_id = value["id"]
        title = value["title"]
        topic = value["topic"]
        section = value["section"]
        description = value["description"]
        source = value["source"]
        if (
            not isinstance(article_id, str)
            or not article_id.strip()
            or not isinstance(title, str)
            or not title.strip()
            or not isinstance(topic, str)
            or not topic.strip()
            or not isinstance(section, str)
            or not section.strip()
            or not isinstance(description, str)
            or not description.strip()
            or not isinstance(source, str)
            or not source.strip()
        ):
            raise ValueError(f"Wiki article at index {index} has an empty or invalid field")
        if value["id"] in seen_ids:
            raise ValueError(f"Duplicate Wiki article id: {article_id}")
        seen_ids.add(article_id)
        articles.append(
            WikiArticle(
                id=article_id,
                title=title,
                topic=topic,
                section=section,
                description=description,
                source=source,
            )
        )
    return articles


def search_articles(
    articles: list[WikiArticle],
    query: str = "",
    topic: str = "All topics",
) -> list[WikiArticle]:
    normalized_query = query.strip().casefold()
    normalized_topic = topic.casefold()
    results = [
        article
        for article in articles
        if (
            normalized_topic == "all topics"
            or article.topic.casefold() == normalized_topic
        )
        and (
            not normalized_query
            or normalized_query
            in " ".join(
                (
                    article.title,
                    article.topic,
                    article_folder(article),
                    article.section,
                    article.description,
                )
            ).casefold()
        )
    ]
    return sorted(results, key=lambda article: (article.title.casefold(), article.id))
