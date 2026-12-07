from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
import re
import sqlite3
import unicodedata


LOGGER = logging.getLogger("storyteller.wiki.import")


def _text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    cleaned = value.replace("\u00a0", " ").replace("\ufffd", "")
    return " ".join(cleaned.split()).strip()


def _description(value: object, title: str = "") -> str:
    text = _text(value)
    if title and text.casefold().startswith(f"{title}:".casefold()):
        text = text[len(title) + 1 :].strip()
    return text


def _slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").casefold()
    return re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-") or "article"


def _article(
    source: str,
    row_number: int,
    title: str,
    topic: str,
    section: str,
    description: str,
    source_label: str,
) -> dict[str, str]:
    return {
        "id": f"{_slug(source)}-{row_number}-{_slug(title)}",
        "title": title,
        "topic": topic,
        "section": section,
        "description": description,
        "source": source_label,
    }


def import_articles(database_path: Path) -> list[dict[str, str]]:
    if not database_path.is_file():
        raise FileNotFoundError(f"Legacy reference database not found: {database_path}")

    connection = sqlite3.connect(f"file:{database_path.resolve()}?mode=ro", uri=True)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        articles: list[dict[str, str]] = []

        if "Genre_SubGenre" in tables:
            for row_number, row in enumerate(
                connection.execute(
                    'SELECT "Genre", "SubGenre", "SubGenre_Description" '
                    'FROM "Genre_SubGenre"'
                ),
                start=1,
            ):
                genre, subgenre, description_value = row
                title = _text(subgenre)
                description = _description(description_value, title)
                if (
                    not title
                    or title.startswith(">>>")
                    or not description
                    or description.startswith(">>>")
                ):
                    continue
                articles.append(
                    _article(
                        "Genre_SubGenre",
                        row_number,
                        title,
                        "Genres and subgenres",
                        _text(genre),
                        description,
                        "Legacy reference collection: genre entries",
                    )
                )

        if "LitRPG_Definitions_Tropes" in tables:
            for row_number, row in enumerate(
                connection.execute(
                    'SELECT "Category", "SubCategory", '
                    '"Description_SubvertTheGenre" FROM "LitRPG_Definitions_Tropes"'
                ),
                start=1,
            ):
                category, subcategory, description_value = row
                title = _text(subcategory)
                description = _description(description_value, title)
                if not title or not description:
                    continue
                description = re.split(
                    r"\s+(?=(?:Your\b|Instead of\b|You could\b|You can\b|"
                    r"Perhaps\b|This could\b|These could\b))",
                    description,
                    maxsplit=1,
                    flags=re.IGNORECASE,
                )[0].strip()
                if description.casefold().startswith("instead of "):
                    if title.casefold() == "inventory system":
                        description = (
                            "A framework for what characters can carry, access, "
                            "store, or retrieve, and under what constraints."
                        )
                    else:
                        continue
                articles.append(
                    _article(
                        "LitRPG_Definitions_Tropes",
                        row_number,
                        title,
                        "Genre conventions",
                        _text(category).replace("_", " "),
                        description,
                        "Legacy reference collection: genre conventions",
                    )
                )

        if "Character_Class_List" in tables:
            for row_number, row in enumerate(
                connection.execute(
                    'SELECT "Character_Category", "Character_Class", '
                    '"Character_Class_Description" FROM "Character_Class_List"'
                ),
                start=1,
            ):
                category, title_value, description_value = row
                title = _text(title_value)
                description = _description(description_value, title)
                if not title or not description:
                    continue
                articles.append(
                    _article(
                        "Character_Class_List",
                        row_number,
                        title,
                        "Character archetypes",
                        _text(category).replace("_", " "),
                        description,
                        "Legacy reference collection: character archetypes",
                    )
                )

        if "Story_Archetype" in tables:
            for row_number, row in enumerate(
                connection.execute(
                    'SELECT "Story_Archetype", "Unnamed: 1" FROM "Story_Archetype"'
                ),
                start=1,
            ):
                title_value, description_value = row
                title = _text(title_value).rstrip(":")
                description = _text(description_value)
                if not title or title.casefold() == "story_archetype" or not description:
                    continue
                description = re.sub(
                    r"^Key Expectations:\s*", "", description, flags=re.IGNORECASE
                )
                articles.append(
                    _article(
                        "Story_Archetype",
                        row_number,
                        title,
                        "Story archetypes",
                        "Archetypes",
                        description,
                        "Legacy reference collection: story archetypes",
                    )
                )
        return articles
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import reviewed legacy reference tables into the Wiki catalog."
    )
    parser.add_argument("database", type=Path, help="Path to the legacy SQLite database")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("storyteller/wiki/library.json"),
        help="Output JSON catalog path",
    )
    arguments = parser.parse_args()

    articles = import_articles(arguments.database)
    if not articles:
        raise ValueError(f"No supported reference articles found in {arguments.database}")
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(
        json.dumps(articles, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    LOGGER.info("Imported %s Wiki articles into %s", len(articles), arguments.output)
    print(f"Imported {len(articles)} Wiki articles into {arguments.output}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
