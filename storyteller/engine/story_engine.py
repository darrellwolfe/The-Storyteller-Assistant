from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from typing import Any, Iterable

from storyteller.engine.graph_manager import GraphManager
from storyteller.engine.character_dashboard import CharacterDashboard, build_character_dashboard
from storyteller.engine.context_builder import ContextBundle, build_context_bundle
from storyteller.engine.metadata_parser import MetadataParser
from storyteller.engine.relationship_explorer import EntityRelationship, build_relationships
from storyteller.engine.review_mode import ReviewNotes, ReviewNotesStore
from storyteller.engine.timeline import TimelineReport, build_timeline
from storyteller.engine.statistics import (
    ManuscriptStatistics,
    TextStatistics,
    calculate_manuscript_statistics,
    calculate_scene_statistics,
)
from storyteller.engine.storyql import execute_storyql
from storyteller.engine.progression import (
    CharacterProgression,
    build_character_progression,
    progression_chart_values,
)
from storyteller.engine.plot_arcs import PlotlineArcReport, build_plotline_arcs
from storyteller.models.project import (
    PRESET_ENTITY_TYPES,
    ROUTABLE_ENTITY_TYPES,
    Project,
    StoryEntity,
)
from storyteller.storage.cache import SQLiteCache


class StoryEngine:
    MARKDOWN_SUFFIXES = {".md", ".markdown"}

    def __init__(self, project: Project):
        self.project = project
        self.parser = MetadataParser()
        self.graph = GraphManager()
        self.cache = SQLiteCache(project.root)
        self.review_notes = ReviewNotesStore(project.root)
        self.entities: list[StoryEntity] = []

    @staticmethod
    def create_project(root: Path, name: str | None = None) -> Project:
        root = root.expanduser().resolve()
        root.mkdir(parents=True, exist_ok=True)
        project_name = name or root.name
        project = Project(root=root, name=project_name)
        for directory in project.directories:
            (root / directory).mkdir(parents=True, exist_ok=True)
        (root / "storyteller.json").write_text(
            json.dumps(
                {
                    "name": project_name,
                    "version": 1,
                    "directories": project.directories,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return project

    @staticmethod
    def create_starter_project(root: Path, name: str | None = None) -> Project:
        project = StoryEngine.create_project(root, name)
        engine = StoryEngine(project)
        try:
            character = engine.create_entity("character", "Mara")
            character.metadata["description"] = (
                "A patient harbor watch keeper who notices details others miss."
            )
            character.body = (
                "Mara keeps the harbor lanterns burning and trusts evidence "
                "over rumor."
            )
            engine.save_entity(character)
            progression = engine.create_entity(
                "progression",
                "Mara Progression",
                "Progressions",
            )
            progression.metadata.update(
                {
                    "character": "Mara",
                    "progression_columns": [
                        {"key": "power", "label": "Power", "type": "rank"},
                        {"key": "ability", "label": "Ability", "type": "text"},
                    ],
                    "progression_rows": [
                        {
                            "title": "Awakening",
                            "story_day": "1",
                            "scene": "The Bell at Dusk",
                            "reason": "First heard the harbor bell",
                            "values": {
                                "power": "C",
                                "ability": "Lantern Sense",
                            },
                        }
                    ],
                    "status": "active",
                }
            )
            engine.save_entity(progression)

            location = engine.create_entity("location", "Dawn Harbor")
            location.metadata["description"] = (
                "A sheltered harbor where fishing boats arrive before sunrise."
            )
            location.body = (
                "The harbor is built around a narrow stone quay and an old "
                "bell tower."
            )
            engine.save_entity(location)

            plotline = engine.create_entity("plotline", "The Missing Lantern")
            plotline.metadata["description"] = (
                "A storm is approaching and the harbor beacon has vanished."
            )
            plotline.metadata["arc_type"] = "main"
            plotline.metadata["arc_status"] = "active"
            plotline.metadata["milestones"] = [
                "Hook",
                "Inciting Incident",
                "Midpoint",
                "Climax",
                "Resolution",
            ]
            plotline.body = (
                "Follow Mara as she searches the harbor for the missing "
                "lantern before dusk."
            )
            engine.save_entity(plotline)

            scene_one = engine.create_entity("scene", "The Bell at Dusk")
            scene_one.metadata.update(
                {
                    "pov": "Mara",
                    "story_day": 1,
                    "characters": ["Mara"],
                    "locations": ["Dawn Harbor"],
                    "plotlines": ["The Missing Lantern"],
                    "plotline_beats": {"The Missing Lantern": "Hook"},
                    "status": "draft",
                }
            )
            scene_one.body = (
                "The harbor bell sounded twice, though Mara had not lit the "
                "rope. Beyond the quay, the storm gathered behind the islands."
            )
            engine.save_entity(scene_one)

            scene_two = engine.create_entity("scene", "Lanterns at Low Tide")
            scene_two.metadata.update(
                {
                    "pov": "Mara",
                    "story_day": 2,
                    "characters": ["Mara"],
                    "locations": ["Dawn Harbor"],
                    "plotlines": ["The Missing Lantern"],
                    "plotline_beats": {"The Missing Lantern": "Midpoint"},
                    "status": "draft",
                }
            )
            scene_two.body = (
                "At low tide Mara found a brass fitting where the beacon "
                "should have been. The tide was carrying it north."
            )
            engine.save_entity(scene_two)

            engine.reindex()
            return engine.project
        finally:
            engine.close()

    @staticmethod
    def open_project(root: Path) -> Project:
        root = root.expanduser().resolve()
        config_path = root / "storyteller.json"
        if not config_path.is_file():
            raise ValueError(f"Not a Storyteller project: {root}")
        config = json.loads(config_path.read_text(encoding="utf-8"))
        raw_target = config.get("target_word_count")
        target_word_count = None
        if isinstance(raw_target, int) and not isinstance(raw_target, bool):
            target_word_count = max(0, raw_target)
        configured_directories = dict(Project(root=root, name=root.name).directories)
        configured_directories.update(dict(config.get("directories", {})))
        return Project(
            root=root,
            name=str(config.get("name", root.name)),
            target_word_count=target_word_count,
            manuscript_title=str(config.get("manuscript_title", "")),
            copyright_text=str(config.get("copyright_text", "")),
            dedication=str(config.get("dedication", "")),
            author_name=str(config.get("author_name", "")),
            directories=configured_directories,
        )

    def save_project_settings(self) -> None:
        config_path = self.project.root / "storyteller.json"
        if config_path.is_file():
            config = json.loads(config_path.read_text(encoding="utf-8"))
        else:
            config = {}
        config["name"] = self.project.name
        config["version"] = config.get("version", 1)
        config["directories"] = self.project.directories
        if self.project.target_word_count is None:
            config.pop("target_word_count", None)
        else:
            config["target_word_count"] = max(0, int(self.project.target_word_count))
        if self.project.manuscript_title:
            config["manuscript_title"] = self.project.manuscript_title
        else:
            config.pop("manuscript_title", None)
        if self.project.copyright_text:
            config["copyright_text"] = self.project.copyright_text
        else:
            config.pop("copyright_text", None)
        if self.project.dedication:
            config["dedication"] = self.project.dedication
        else:
            config.pop("dedication", None)
        if self.project.author_name:
            config["author_name"] = self.project.author_name
        else:
            config.pop("author_name", None)
        temporary = config_path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(config, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary.replace(config_path)

    def set_target_word_count(self, target_word_count: int | None) -> None:
        if target_word_count is not None:
            target_word_count = max(0, int(target_word_count))
        self.project.target_word_count = target_word_count or None
        self.save_project_settings()

    def set_author_name(self, author_name: str) -> None:
        self.project.author_name = author_name.strip()
        self.save_project_settings()

    def create_backup(self, destination_directory: Path | None = None) -> Path:
        root = self.project.root.resolve()
        if destination_directory is None:
            destination_directory = root.parent / "Storyteller Backups"
        destination_directory = destination_directory.expanduser().resolve()
        destination_directory.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        safe_name = "".join(
            character if character.isalnum() or character in "._- " else "-"
            for character in self.project.name
        ).strip() or "Project"
        backup_path = destination_directory / f"{safe_name}-{timestamp}.zip"

        with zipfile.ZipFile(
            backup_path,
            "w",
            compression=zipfile.ZIP_DEFLATED,
        ) as archive:
            for source in sorted(root.rglob("*")):
                if not source.is_file():
                    continue
                relative = source.relative_to(root)
                if relative.as_posix() in {
                    ".storyteller/cache.sqlite3",
                    ".storyteller/cache.sqlite",
                }:
                    continue
                if source.suffix.casefold() == ".tmp":
                    continue
                archive.write(source, relative.as_posix())
        return backup_path

    def restore_backup(self, backup_path: Path) -> Path:
        backup_path = backup_path.expanduser().resolve()
        if not backup_path.is_file():
            raise ValueError(f"Backup does not exist: {backup_path}")
        root = self.project.root.resolve()

        with zipfile.ZipFile(backup_path, "r") as archive:
            names = archive.namelist()
            if "storyteller.json" not in names:
                raise ValueError("This is not a Storyteller project backup.")
            for name in names:
                normalized = name.replace("\\", "/")
                parts = Path(normalized).parts
                if (
                    normalized.startswith("/")
                    or ".." in parts
                    or normalized.startswith("../")
                    or normalized.endswith("/")
                ):
                    raise ValueError("The backup contains an unsafe file path.")

            safety_backup = self.create_backup()
            with tempfile.TemporaryDirectory(
                prefix="storyteller-restore-",
                dir=str(root.parent),
            ) as temporary_directory:
                temporary_root = Path(temporary_directory)
                for name in names:
                    normalized = name.replace("\\", "/")
                    if normalized.endswith("/"):
                        continue
                    if normalized in {
                        ".storyteller/cache.sqlite3",
                        ".storyteller/cache.sqlite",
                    }:
                        continue
                    staged_file = temporary_root.joinpath(*normalized.split("/"))
                    staged_file.parent.mkdir(parents=True, exist_ok=True)
                    staged_file.write_bytes(archive.read(name))
                staged_root = temporary_root
                if not (staged_root / "storyteller.json").is_file():
                    raise ValueError("This backup does not contain a project configuration.")
                for source in sorted(staged_root.rglob("*")):
                    if not source.is_file():
                        continue
                    relative = source.relative_to(staged_root)
                    if relative.as_posix() in {
                        ".storyteller/cache.sqlite3",
                        ".storyteller/cache.sqlite",
                    }:
                        continue
                    destination = root / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)

        self.reindex()
        return safety_backup

    def discover_markdown(self) -> Iterable[Path]:
        return sorted(
            path
            for path in self.project.root.rglob("*")
            if path.is_file()
            and path.suffix.lower() in self.MARKDOWN_SUFFIXES
            and ".storyteller" not in path.parts
        )

    def reindex(self) -> list[StoryEntity]:
        entities = []
        for path in self.discover_markdown():
            entity = self.parser.parse(path, self._inferred_entity_type(path))
            normalized_type = entity.type.strip().casefold()
            if normalized_type not in ROUTABLE_ENTITY_TYPES:
                entity.type = "note"
                entity.metadata["type"] = "note"
            else:
                entity.type = normalized_type
            entities.append(entity)
        relationships = self.graph.rebuild(entities)
        self.cache.replace_entities(entities, relationships)
        self.entities = entities
        return entities

    def _inferred_entity_type(self, path: Path) -> str | None:
        relative_parts = tuple(
            part.casefold()
            for part in path.relative_to(self.project.root).parts
        )
        configured_directories = sorted(
            (
                (Path(directory).parts, entity_type)
                for directory, entity_type in self.project.directories.items()
            ),
            key=lambda item: len(item[0]),
            reverse=True,
        )
        for directory_parts, entity_type in configured_directories:
            normalized_parts = tuple(part.casefold() for part in directory_parts)
            if relative_parts[: len(normalized_parts)] == normalized_parts:
                normalized_type = str(entity_type).strip().casefold()
                if normalized_type in ROUTABLE_ENTITY_TYPES:
                    return normalized_type
        return "note"

    def search(self, query: str) -> list[dict]:
        if not query.strip():
            return []
        return self.cache.search(query.strip())

    def timeline(self) -> TimelineReport:
        return build_timeline(self.entities)

    def character_dashboard(self, character: StoryEntity) -> CharacterDashboard:
        return build_character_dashboard(character, self.entities)

    def character_progression(self, character: StoryEntity) -> CharacterProgression:
        return build_character_progression(character, self.entities)

    def save_character_progression(
        self,
        character: StoryEntity,
        columns: list[dict[str, str]],
        rows: list[dict[str, Any]],
    ) -> CharacterProgression:
        existing = next(
            (
                entity
                for entity in self.entities
                if entity.type.strip().casefold().rstrip("s") == "progression"
                and str(entity.metadata.get("character", "")).strip().casefold()
                == character.title.strip().casefold()
            ),
            None,
        )
        if existing is None:
            existing = self.create_entity(
                "progression",
                f"{character.title} Progression",
                "Progressions",
            )
        existing.metadata["character"] = character.title
        existing.metadata["progression_columns"] = columns
        existing.metadata["progression_rows"] = rows
        existing.metadata["status"] = "active"
        self.save_entity(existing)
        return build_character_progression(character, self.entities)

    def progression_chart_values(
        self,
        character: StoryEntity,
        column_key: str,
    ) -> tuple[tuple[str, float], ...]:
        return progression_chart_values(
            build_character_progression(character, self.entities),
            column_key,
        )

    def plotline_arcs(self) -> PlotlineArcReport:
        return build_plotline_arcs(self.entities)

    def relationships_for(self, entity: StoryEntity) -> list[EntityRelationship]:
        return build_relationships(entity, self.graph, self.entities)

    def build_context(
        self,
        entity: StoryEntity,
        include_related: bool = True,
        include_body: bool = True,
    ) -> ContextBundle:
        return build_context_bundle(
            entity,
            self.graph,
            self.entities,
            self.project.root,
            include_related=include_related,
            include_body=include_body,
        )

    def review_notes_for(self, scene: StoryEntity) -> ReviewNotes:
        return self.review_notes.load(scene)

    def save_review_notes(self, scene: StoryEntity, text: str) -> ReviewNotes:
        return self.review_notes.save(scene, text)

    def scene_statistics(self, scene: StoryEntity) -> TextStatistics:
        return calculate_scene_statistics(scene)

    def query_storyql(self, query: str) -> tuple[StoryEntity, ...]:
        return execute_storyql(query, self.entities)

    def manuscript_statistics(self) -> ManuscriptStatistics:
        return calculate_manuscript_statistics(
            self.entities,
            self.project.target_word_count,
        )

    def save_entity(
        self,
        entity: StoryEntity,
        reindex: bool = True,
    ) -> StoryEntity:
        if self.project.author_name:
            entity.metadata["last_edited_by"] = self.project.author_name
        entity.metadata["last_edited_at"] = (
            datetime.now(timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
        self.parser.save(entity)
        if reindex:
            self.reindex()
        return entity

    def save_all_entities(self) -> int:
        """Write every indexed Markdown entity, then rebuild the index once."""
        edited_at = (
            datetime.now(timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )
        for entity in self.entities:
            if self.project.author_name:
                entity.metadata["last_edited_by"] = self.project.author_name
            entity.metadata["last_edited_at"] = edited_at
            self.parser.save(entity)
        self.reindex()
        return len(self.entities)

    def reclassify_entity(self, entity: StoryEntity, entity_type: str) -> StoryEntity:
        entity_type = str(entity_type).strip().casefold()
        if entity_type not in ROUTABLE_ENTITY_TYPES:
            entity_type = "note"
        directory = next(
            (name for name, kind in self.project.directories.items() if kind == entity_type),
            "Inbox",
        )
        destination = self.project.root / directory
        destination.mkdir(parents=True, exist_ok=True)
        entity.type = entity_type
        entity.metadata["type"] = entity_type
        if entity.path.parent.resolve() != destination.resolve():
            return self.move_entity(entity, destination)
        return self.save_entity(entity)

    def create_entity(
        self,
        entity_type: str = "note",
        title: str = "Untitled",
        directory: str | None = None,
    ) -> StoryEntity:
        entity_type = str(entity_type).strip().casefold()
        if entity_type not in ROUTABLE_ENTITY_TYPES:
            entity_type = "note"
        directory = directory or next(
            (name for name, kind in self.project.directories.items() if kind == entity_type),
            "Inbox",
        )
        path = self.project.root / directory
        path.mkdir(parents=True, exist_ok=True)
        filename = "".join(character if character.isalnum() or character in "._- " else "-" for character in title).strip()
        filename = filename or "Untitled"
        destination = path / f"{filename}.md"
        counter = 2
        while destination.exists():
            destination = path / f"{filename}-{counter}.md"
            counter += 1
        entity = StoryEntity(
            path=destination,
            type=entity_type,
            title=title,
            body="",
            metadata={"type": entity_type, "title": title, "status": "draft"},
        )
        self.save_entity(entity)
        return entity

    def import_file(
        self,
        source: Path,
        entity_type: str = "note",
        directory: str | None = None,
    ) -> StoryEntity:
        source = source.expanduser().resolve()
        if not source.is_file():
            raise ValueError(f"Import file does not exist: {source}")
        if source.suffix.casefold() not in {".md", ".markdown", ".txt"}:
            raise ValueError("Supported import formats are Markdown and plain text.")

        if source.suffix.casefold() in {".md", ".markdown"}:
            imported = self.parser.parse(source)
            title = str(imported.metadata.get("title", "")).strip() or source.stem
            body = imported.body
            metadata = dict(imported.metadata)
            metadata.setdefault("type", entity_type)
            metadata.setdefault("title", title)
            imported_type = str(metadata.get("type", entity_type)).strip() or entity_type
        else:
            title = source.stem
            body = source.read_text(encoding="utf-8")
            metadata = {"type": entity_type, "title": title, "status": "draft"}
            imported_type = entity_type
        imported_type = str(imported_type).strip().casefold()
        if imported_type not in ROUTABLE_ENTITY_TYPES:
            imported_type = "note"

        entity = self.create_entity(
            imported_type,
            title,
            directory=directory,
        )
        entity.body = body
        entity.metadata.update(metadata)
        entity.metadata["type"] = imported_type
        entity.metadata["title"] = title
        self.save_entity(entity)
        return entity

    def export_entities(
        self,
        destination: Path,
        entities: Iterable[StoryEntity],
        *,
        title: str = "",
        copyright_text: str = "",
        dedication: str = "",
    ) -> Path:
        destination = destination.expanduser().resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        suffix = destination.suffix.casefold()
        if suffix == ".docx":
            from storyteller.engine.manuscript import export_docx

            return export_docx(
                destination,
                entities,
                title,
                copyright_text,
                dedication,
            )
        if suffix not in {".md", ".markdown", ".txt"}:
            raise ValueError("Supported export formats are DOCX, Markdown, and plain text.")
        from storyteller.engine.manuscript import export_markdown

        return export_markdown(
            destination,
            entities,
            title,
            copyright_text,
            dedication,
        )

    def create_folder(self, parent: Path, name: str) -> Path:
        root = self.project.root.resolve()
        parent = parent.resolve()
        try:
            parent.relative_to(root)
        except ValueError as error:
            raise ValueError("Folders must be created inside the project.") from error
        folder_name = name.strip()
        if (
            not folder_name
            or folder_name in {".", ".."}
            or Path(folder_name).name != folder_name
            or folder_name.casefold() == ".storyteller"
        ):
            raise ValueError("Enter a folder name without a path.")
        if not parent.is_dir():
            raise ValueError(f"Folder does not exist: {parent}")
        destination = parent / folder_name
        destination.mkdir()
        return destination

    def move_folder(self, source: Path, destination_directory: Path) -> Path:
        root = self.project.root.resolve()
        source = source.resolve()
        destination_directory = destination_directory.resolve()
        try:
            source.relative_to(root)
            destination_directory.relative_to(root)
        except ValueError as error:
            raise ValueError("Folders must stay inside the project.") from error
        if source == root:
            raise ValueError("The project root cannot be moved.")
        if not source.is_dir():
            raise ValueError(f"Folder does not exist: {source}")
        if not destination_directory.is_dir():
            raise ValueError(f"Destination folder does not exist: {destination_directory}")
        if source.parent.resolve() == destination_directory:
            return source
        if destination_directory == source or source in destination_directory.parents:
            raise ValueError("A folder cannot be moved inside itself.")

        destination = destination_directory / source.name
        counter = 2
        while destination.exists():
            destination = destination_directory / f"{source.name}-{counter}"
            counter += 1
        shutil.move(str(source), str(destination))
        self.reindex()
        return destination

    def rename_folder(self, source: Path, name: str) -> Path:
        root = self.project.root.resolve()
        source = source.resolve()
        folder_name = name.strip()
        if (
            not folder_name
            or folder_name in {".", ".."}
            or Path(folder_name).name != folder_name
            or folder_name.casefold() == ".storyteller"
        ):
            raise ValueError("Enter a folder name without a path.")
        try:
            source.relative_to(root)
        except ValueError as error:
            raise ValueError("Folders must stay inside the project.") from error
        if source == root or not source.is_dir():
            raise ValueError("Folder does not exist.")
        destination = source.parent / folder_name
        if destination.exists():
            raise ValueError("A file or folder already has that name.")
        source.rename(destination)
        self.reindex()
        return destination

    def rename_entity(self, entity: "StoryEntity", name: str) -> Path:
        title = name.strip()
        if not title:
            raise ValueError("Enter a name.")
        filename = "".join(
            character
            if character.isalnum() or character in "._- "
            else "-"
            for character in title
        ).strip()
        filename = filename or "Untitled"
        destination = entity.path.with_name(f"{filename}{entity.path.suffix}")
        if destination.resolve() != entity.path.resolve():
            if destination.exists():
                raise ValueError("A file or folder already has that name.")
            entity.path.rename(destination)
            entity.path = destination
        entity.title = title
        entity.metadata["title"] = title
        self.save_entity(entity)
        return entity.path

    def rename_file(self, source: Path, name: str) -> Path:
        root = self.project.root.resolve()
        source = source.resolve()
        try:
            source.relative_to(root)
        except ValueError as error:
            raise ValueError("Project files must stay inside the project.") from error
        if not source.is_file():
            raise ValueError("File does not exist.")
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Enter a name.")
        destination = source.with_name(clean_name + source.suffix)
        if destination.exists():
            raise ValueError("A file or folder already has that name.")
        source.rename(destination)
        if source.suffix.casefold() in self.MARKDOWN_SUFFIXES:
            self.reindex()
        return destination

    def copy_project_item(self, source: Path) -> Path:
        root = self.project.root.resolve()
        source = source.resolve()
        try:
            source.relative_to(root)
        except ValueError as error:
            raise ValueError("Project items must stay inside the project.") from error
        if source == root or source == root / "storyteller.json":
            raise ValueError("The project root and project configuration cannot be copied.")
        if ".storyteller" in source.parts:
            raise ValueError("Internal project files cannot be copied.")
        if source.is_dir():
            destination = source.parent / f"{source.name} Copy"
            counter = 2
            while destination.exists():
                destination = source.parent / f"{source.name} Copy {counter}"
                counter += 1
            shutil.copytree(source, destination)
        elif source.is_file():
            destination = source.with_name(f"{source.stem} Copy{source.suffix}")
            counter = 2
            while destination.exists():
                destination = source.with_name(
                    f"{source.stem} Copy {counter}{source.suffix}"
                )
                counter += 1
            shutil.copy2(source, destination)
        else:
            raise ValueError("Project item does not exist.")
        self.reindex()
        return destination

    def delete_project_item(self, source: Path) -> None:
        root = self.project.root.resolve()
        source = source.resolve()
        try:
            source.relative_to(root)
        except ValueError as error:
            raise ValueError("Project items must stay inside the project.") from error
        if source == root:
            raise ValueError("The project root cannot be deleted.")
        if source == root / "storyteller.json":
            raise ValueError("The project configuration cannot be deleted.")
        if ".storyteller" in source.parts:
            raise ValueError("Internal project files cannot be deleted.")
        if source.is_dir():
            shutil.rmtree(source)
        elif source.is_file():
            source.unlink()
        else:
            raise ValueError("Project item does not exist.")
        self.reindex()

    def move_entity(self, entity: StoryEntity, destination_directory: Path) -> StoryEntity:
        root = self.project.root.resolve()
        destination_directory = destination_directory.resolve()
        try:
            destination_directory.relative_to(root)
            entity.path.resolve().relative_to(root)
        except ValueError as error:
            raise ValueError("Story files must stay inside the project.") from error
        if not destination_directory.is_dir():
            raise ValueError(f"Destination folder does not exist: {destination_directory}")
        if entity.path.parent.resolve() == destination_directory:
            return entity

        destination_entities = [
            item
            for item in self.entities
            if item.path.parent.resolve() == destination_directory
        ]
        destination_entities.sort(key=self._entity_order_key)
        destination = destination_directory / entity.path.name
        counter = 2
        while destination.exists():
            destination = destination_directory / f"{entity.path.stem}-{counter}{entity.path.suffix}"
            counter += 1
        shutil.move(str(entity.path), str(destination))
        entity.path = destination
        destination_entities.append(entity)
        for index, sibling in enumerate(destination_entities):
            sibling.metadata["sort_order"] = index
            self.parser.save(sibling)
        self.reindex()
        return entity

    def move_file(self, source: Path, destination_directory: Path) -> Path:
        root = self.project.root.resolve()
        source = source.resolve()
        destination_directory = destination_directory.resolve()
        try:
            source.relative_to(root)
            destination_directory.relative_to(root)
        except ValueError as error:
            raise ValueError("Project files must stay inside the project.") from error
        if source == root / "storyteller.json" or ".storyteller" in source.parts:
            raise ValueError("Project configuration and cache files cannot be moved.")
        if not source.is_file():
            raise ValueError(f"File does not exist: {source}")
        if not destination_directory.is_dir():
            raise ValueError(f"Destination folder does not exist: {destination_directory}")
        if source.parent == destination_directory:
            return source

        destination = destination_directory / source.name
        counter = 2
        while destination.exists():
            destination = destination_directory / f"{source.stem}-{counter}{source.suffix}"
            counter += 1
        shutil.move(str(source), str(destination))
        if source.suffix.casefold() in self.MARKDOWN_SUFFIXES:
            self.reindex()
        return destination

    def reorder_entities(self, directory: Path, ordered_paths: list[Path]) -> None:
        root = self.project.root.resolve()
        directory = directory.resolve()
        try:
            directory.relative_to(root)
        except ValueError as error:
            raise ValueError("Story files must stay inside the project.") from error

        siblings = {
            entity.path.resolve(): entity
            for entity in self.entities
            if entity.path.parent.resolve() == directory
        }
        normalized_paths = [path.resolve() for path in ordered_paths]
        if len(normalized_paths) != len(set(normalized_paths)) or set(normalized_paths) != set(siblings):
            raise ValueError("The new order must include every story file in the folder exactly once.")
        for index, path in enumerate(normalized_paths):
            entity = siblings[path]
            entity.metadata["sort_order"] = index
            self.parser.save(entity)
        self.reindex()

    @staticmethod
    def _entity_order_key(entity: StoryEntity) -> tuple:
        order = entity.metadata.get("sort_order")
        if isinstance(order, bool):
            order = None
        try:
            numeric_order = int(order) if order is not None else None
        except (TypeError, ValueError):
            numeric_order = None
        if numeric_order is None:
            return (1, 0, entity.title.casefold(), entity.path.name.casefold())
        return (0, numeric_order, entity.title.casefold(), entity.path.name.casefold())

    def close(self) -> None:
        self.cache.close()
