"""Media management system for story projects.

Handles import, organization, and linking of media files (images, audio, video, documents)
to story entities. Media files are stored in the project's Assets folder with metadata
tracking in scene frontmatter.
"""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal
from urllib.parse import quote
import uuid

from storyteller.models.project import StoryEntity

if TYPE_CHECKING:
    from storyteller.engine.story_engine import StoryEngine

LOGGER = logging.getLogger("storyteller.engine.media_manager")

# Supported media file extensions by category
MEDIA_TYPES = {
    "image": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".tiff"},
    "audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"},
    "video": {".mp4", ".webm", ".mkv", ".mov", ".avi", ".flv", ".wmv", ".m4v"},
    "document": {".pdf", ".txt", ".doc", ".docx", ".odt"},
}

# Map all extensions to their category
EXTENSION_TO_CATEGORY = {}
for category, extensions in MEDIA_TYPES.items():
    for ext in extensions:
        EXTENSION_TO_CATEGORY[ext.lower()] = category


@dataclass
class MediaFile:
    """Represents a media file within a project."""

    path: Path
    category: str  # "image", "audio", "video", "document"
    filename: str
    relative_path: str  # Relative to project root

    @property
    def size_mb(self) -> float:
        """File size in megabytes."""
        if self.path.exists():
            return self.path.stat().st_size / (1024 * 1024)
        return 0.0

    @property
    def exists(self) -> bool:
        """Check if the file still exists."""
        return self.path.exists()


class MediaManager:
    """Manages media files within a story project.

    Responsibilities:
    - Import media files from external locations
    - Organize media into asset folders
    - Link media to story entities via metadata
    - Track and validate media files
    - Support drag-and-drop import
    """

    def __init__(self, engine: StoryEngine):
        """Initialize media manager for a project.

        Args:
            engine: The story engine providing project context.
        """
        self.engine = engine
        self.project_root = engine.project.root.resolve()

    def get_assets_directory(self) -> Path:
        """Get or create the project Assets directory.

        Returns:
            Path to the Assets folder.

        Raises:
            RuntimeError: If Assets directory cannot be determined.
        """
        if "Assets" not in self.engine.project.directories:
            raise RuntimeError("Project has no Assets directory configured")

        assets_dir = self.project_root / "Assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        return assets_dir

    def get_media_subdirectory(self, category: str) -> Path:
        """Get or create a subdirectory for a media category.

        Args:
            category: One of "image", "audio", "video", "document".

        Returns:
            Path to the category subdirectory.

        Raises:
            ValueError: If category is not supported.
        """
        if category not in MEDIA_TYPES:
            raise ValueError(f"Unknown media category: {category}")

        assets_dir = self.get_assets_directory()
        category_dir = assets_dir / category.capitalize()
        category_dir.mkdir(parents=True, exist_ok=True)
        return category_dir

    def import_media(
        self,
        source_path: Path,
        category: str | None = None,
    ) -> MediaFile:
        """Import a media file into the project.

        Args:
            source_path: Path to the source media file.
            category: Media category. If None, inferred from file extension.

        Returns:
            MediaFile object representing the imported file.

        Raises:
            FileNotFoundError: If source file doesn't exist.
            ValueError: If file type is not supported.
            RuntimeError: If import fails.
        """
        if not source_path.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")

        source_path = source_path.resolve()
        ext = source_path.suffix.lower()

        # Determine category
        if category is None:
            category = EXTENSION_TO_CATEGORY.get(ext)
            if category is None:
                raise ValueError(f"Unsupported file type: {ext}")
        elif category not in MEDIA_TYPES:
            raise ValueError(f"Unknown media category: {category}")

        # Check if extension is valid for the category
        if ext not in MEDIA_TYPES[category]:
            raise ValueError(
                f"File {source_path.name} with extension {ext} is not valid for category {category}"
            )

        # Get destination directory
        dest_dir = self.get_media_subdirectory(category)

        # Generate unique filename to avoid collisions
        dest_filename = self._generate_unique_filename(source_path, dest_dir)
        dest_path = dest_dir / dest_filename

        # Copy file
        try:
            shutil.copy2(source_path, dest_path)
            LOGGER.info("Imported media: %s -> %s", source_path, dest_path)
        except Exception as error:
            raise RuntimeError(f"Failed to import media: {error}") from error

        # Create relative path from project root
        relative_path = dest_path.relative_to(self.project_root).as_posix()

        return MediaFile(
            path=dest_path,
            category=category,
            filename=dest_filename,
            relative_path=relative_path,
        )

    def link_media_to_entity(
        self,
        entity: StoryEntity,
        media_file: MediaFile,
    ) -> None:
        """Link a media file to a story entity via metadata.

        Args:
            entity: The story entity to link to.
            media_file: The media file to link.

        Raises:
            ValueError: If entity or media_file is invalid.
        """
        if entity.path is None:
            raise ValueError("Entity must have a valid path")

        if not media_file.exists:
            raise ValueError("Media file does not exist")

        # Get or create media list in metadata
        media_list = entity.metadata.get("media", [])
        if not isinstance(media_list, list):
            media_list = []

        # Add media reference if not already present
        if media_file.relative_path not in media_list:
            media_list.append(media_file.relative_path)
            entity.metadata["media"] = media_list
            LOGGER.info("Linked media %s to entity %s", media_file.filename, entity.path)

    def unlink_media_from_entity(
        self,
        entity: StoryEntity,
        media_relative_path: str,
    ) -> None:
        """Remove a media reference from a story entity.

        Args:
            entity: The story entity to unlink from.
            media_relative_path: Relative path to the media file.
        """
        media_list = entity.metadata.get("media", [])
        if isinstance(media_list, list) and media_relative_path in media_list:
            media_list.remove(media_relative_path)
            if media_list:
                entity.metadata["media"] = media_list
            else:
                entity.metadata.pop("media", None)
            LOGGER.info("Unlinked media %s from entity %s", media_relative_path, entity.path)

    def get_entity_media(self, entity: StoryEntity) -> list[MediaFile]:
        """Get all media files linked to an entity.

        Args:
            entity: The story entity.

        Returns:
            List of MediaFile objects linked to the entity.
        """
        media_files = []
        media_list = entity.metadata.get("media", [])

        if not isinstance(media_list, list):
            return media_files

        for relative_path in media_list:
            full_path = (self.project_root / relative_path).resolve()
            if full_path.exists():
                ext = full_path.suffix.lower()
                category = EXTENSION_TO_CATEGORY.get(ext, "document")
                media_files.append(
                    MediaFile(
                        path=full_path,
                        category=category,
                        filename=full_path.name,
                        relative_path=relative_path,
                    )
                )

        return media_files

    def list_project_media(self, category: str | None = None) -> list[MediaFile]:
        """List all media files in the project.

        Args:
            category: Filter by category (e.g., "image", "audio"). If None, returns all.

        Returns:
            List of MediaFile objects found in the project.
        """
        media_files = []
        assets_dir = self.get_assets_directory()

        if not assets_dir.exists():
            return media_files

        # Determine which directories to search
        if category:
            if category not in MEDIA_TYPES:
                raise ValueError(f"Unknown media category: {category}")
            search_dirs = [assets_dir / category.capitalize()]
        else:
            search_dirs = [assets_dir / cat.capitalize() for cat in MEDIA_TYPES]

        for search_dir in search_dirs:
            if not search_dir.exists():
                continue

            for file_path in search_dir.rglob("*"):
                if file_path.is_file():
                    ext = file_path.suffix.lower()
                    file_category = EXTENSION_TO_CATEGORY.get(ext)
                    if file_category:
                        relative_path = file_path.relative_to(self.project_root).as_posix()
                        media_files.append(
                            MediaFile(
                                path=file_path,
                                category=file_category,
                                filename=file_path.name,
                                relative_path=relative_path,
                            )
                        )

        return media_files

    def delete_media(self, media_relative_path: str) -> None:
        """Delete a media file from the project.

        Args:
            media_relative_path: Relative path to the media file.

        Raises:
            FileNotFoundError: If the media file doesn't exist.
            RuntimeError: If deletion fails.
        """
        full_path = (self.project_root / media_relative_path).resolve()

        if not full_path.exists():
            raise FileNotFoundError(f"Media file not found: {media_relative_path}")

        try:
            full_path.unlink()
            LOGGER.info("Deleted media: %s", media_relative_path)
        except Exception as error:
            raise RuntimeError(f"Failed to delete media: {error}") from error

    def _generate_unique_filename(self, source_path: Path, dest_dir: Path) -> str:
        """Generate a unique filename to avoid collisions.

        Args:
            source_path: The original file path.
            dest_dir: The destination directory.

        Returns:
            A unique filename.
        """
        name = source_path.stem
        ext = source_path.suffix

        # If file doesn't exist, use original name
        dest_path = dest_dir / f"{name}{ext}"
        if not dest_path.exists():
            return f"{name}{ext}"

        # Add timestamp/uuid to make unique
        unique_id = uuid.uuid4().hex[:8]
        return f"{name}_{unique_id}{ext}"
