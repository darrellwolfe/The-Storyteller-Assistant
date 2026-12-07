from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterable

from storyteller.models.project import StoryEntity


class SQLiteCache:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.path = project_root / ".storyteller" / "cache.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    def _create_schema(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS entities (
                path TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                title TEXT NOT NULL,
                story_day TEXT,
                status TEXT,
                pov TEXT,
                metadata_json TEXT NOT NULL,
                body TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS relationships (
                source TEXT NOT NULL,
                target TEXT NOT NULL,
                relation TEXT NOT NULL,
                PRIMARY KEY (source, target, relation),
                FOREIGN KEY (source) REFERENCES entities(path) ON DELETE CASCADE,
                FOREIGN KEY (target) REFERENCES entities(path) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(type);
            CREATE INDEX IF NOT EXISTS idx_entities_title ON entities(title);
            """
        )
        self.connection.commit()

    def replace_entities(self, entities: Iterable[StoryEntity], relationships: Iterable[tuple[str, str, str]]) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM relationships")
            self.connection.execute("DELETE FROM entities")
            for entity in entities:
                relative = entity.path.relative_to(self.project_root).as_posix()
                metadata = dict(entity.metadata)
                metadata.pop("type", None)
                metadata.pop("title", None)
                metadata.pop("body", None)
                self.connection.execute(
                    """
                    INSERT INTO entities
                        (path, type, title, story_day, status, pov, metadata_json, body)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        relative,
                        str(entity.metadata.get("type", entity.type)),
                        str(entity.metadata.get("title", entity.title)),
                        str(entity.metadata.get("story_day", "")) if entity.metadata.get("story_day") is not None else "",
                        str(entity.metadata.get("status", "")) if entity.metadata.get("status") is not None else "",
                        str(entity.metadata.get("pov", "")) if entity.metadata.get("pov") is not None else "",
                        json.dumps(metadata, ensure_ascii=False),
                        entity.body,
                    ),
                )
            for source, target, relation in relationships:
                source_relative = Path(source).relative_to(self.project_root).as_posix()
                target_relative = Path(target).relative_to(self.project_root).as_posix()
                self.connection.execute(
                    "INSERT OR IGNORE INTO relationships(source, target, relation) VALUES (?, ?, ?)",
                    (source_relative, target_relative, relation),
                )

    def search(self, query: str) -> list[dict]:
        text = f"%{query.lower()}%"
        rows = self.connection.execute(
            """
            SELECT path, type, title, story_day, status, pov, metadata_json, body
            FROM entities
            WHERE lower(title) LIKE ?
               OR lower(body) LIKE ?
               OR lower(metadata_json) LIKE ?
            ORDER BY title COLLATE NOCASE
            """,
            (text, text, text),
        )
        return [
            {
                "path": row[0],
                "type": row[1],
                "title": row[2],
                "story_day": row[3],
                "status": row[4],
                "pov": row[5],
                "metadata": json.loads(row[6]),
                "body": row[7],
            }
            for row in rows.fetchall()
        ]

    def close(self) -> None:
        self.connection.close()
