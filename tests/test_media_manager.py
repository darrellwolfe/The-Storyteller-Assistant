"""Tests for media manager functionality."""

from __future__ import annotations

import tempfile
from pathlib import Path
import shutil

import pytest

from storyteller.engine.media_manager import (
    MediaManager,
    MediaFile,
    MEDIA_TYPES,
    EXTENSION_TO_CATEGORY,
)
from storyteller.engine.story_engine import StoryEngine
from storyteller.models.project import StoryEntity


@pytest.fixture
def temp_project():
    """Create a temporary project for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir)
        
        # Create basic project structure
        (project_root / "Scenes").mkdir()
        (project_root / "Characters").mkdir()
        (project_root / "Assets").mkdir()
        
        # Create project metadata
        import json
        project_metadata = {
            "name": "Test Project",
            "directories": {
                "Scenes": "scene",
                "Characters": "character",
                "Locations": "location",
                "Plotlines": "plotline",
                "Research": "research",
                "Assets": "asset",
                "Inbox": "inbox",
            },
        }
        with open(project_root / "storyteller.json", "w") as f:
            json.dump(project_metadata, f)
        
        # Create a test scene
        test_scene_path = project_root / "Scenes" / "test_scene.md"
        test_scene_path.write_text("---\ntitle: Test Scene\ntype: scene\n---\n# Test\nTest content.")
        
        # Open project with StoryEngine
        project = StoryEngine.open_project(project_root)
        engine = StoryEngine(project)
        
        try:
            yield engine
        finally:
            # Clean up - close the engine and any open resources
            try:
                engine.close()
            except Exception:
                pass


def test_media_manager_initialization(temp_project):
    """Test MediaManager initialization."""
    manager = MediaManager(temp_project)
    assert manager.engine is not None
    assert manager.project_root.exists()


def test_get_assets_directory(temp_project):
    """Test retrieving Assets directory."""
    manager = MediaManager(temp_project)
    assets_dir = manager.get_assets_directory()
    assert assets_dir.name == "Assets"
    assert assets_dir.exists()


def test_get_media_subdirectory(temp_project):
    """Test creating media category subdirectories."""
    manager = MediaManager(temp_project)
    
    image_dir = manager.get_media_subdirectory("image")
    assert image_dir.name == "Image"
    assert image_dir.exists()
    
    audio_dir = manager.get_media_subdirectory("audio")
    assert audio_dir.name == "Audio"
    assert audio_dir.exists()


def test_get_media_subdirectory_invalid_category(temp_project):
    """Test that invalid categories raise ValueError."""
    manager = MediaManager(temp_project)
    with pytest.raises(ValueError):
        manager.get_media_subdirectory("invalid_category")


def test_import_media_image(temp_project):
    """Test importing an image file."""
    manager = MediaManager(temp_project)
    
    # Create a temporary image file to import
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)  # Minimal PNG header
        tmp_path = Path(tmp.name)
    
    try:
        media_file = manager.import_media(tmp_path)
        
        assert media_file.category == "image"
        assert media_file.filename.endswith(".png")
        assert media_file.path.exists()
        assert "Image" in str(media_file.path)
    finally:
        tmp_path.unlink()


def test_import_media_audio(temp_project):
    """Test importing an audio file."""
    manager = MediaManager(temp_project)
    
    # Create a temporary audio file to import
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp.write(b"ID3" + b"\x00" * 100)  # Minimal ID3 header
        tmp_path = Path(tmp.name)
    
    try:
        media_file = manager.import_media(tmp_path)
        
        assert media_file.category == "audio"
        assert media_file.filename.endswith(".mp3")
        assert media_file.path.exists()
        assert "Audio" in str(media_file.path)
    finally:
        tmp_path.unlink()


def test_import_media_unsupported_type(temp_project):
    """Test that importing unsupported file types raises ValueError."""
    manager = MediaManager(temp_project)
    
    with tempfile.NamedTemporaryFile(suffix=".xyz", delete=False) as tmp:
        tmp.write(b"unsupported")
        tmp_path = Path(tmp.name)
    
    try:
        with pytest.raises(ValueError, match="Unsupported file type"):
            manager.import_media(tmp_path)
    finally:
        tmp_path.unlink()


def test_import_media_nonexistent_file(temp_project):
    """Test that importing nonexistent file raises FileNotFoundError."""
    manager = MediaManager(temp_project)
    
    with pytest.raises(FileNotFoundError):
        manager.import_media(Path("/nonexistent/file.png"))


def test_link_media_to_entity(temp_project):
    """Test linking media to a story entity."""
    manager = MediaManager(temp_project)
    
    # Create and import a test media file
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
        tmp_path = Path(tmp.name)
    
    try:
        media_file = manager.import_media(tmp_path)
        
        # Create a test entity
        entity = StoryEntity(
            path=temp_project.project.root / "Scenes" / "test.md",
            title="Test Scene",
            type="scene",
            body="Test content",
        )
        
        # Link media to entity
        manager.link_media_to_entity(entity, media_file)
        
        assert "media" in entity.metadata
        assert media_file.relative_path in entity.metadata["media"]
    finally:
        tmp_path.unlink()


def test_unlink_media_from_entity(temp_project):
    """Test removing media link from entity."""
    manager = MediaManager(temp_project)
    
    entity = StoryEntity(
        path=temp_project.project.root / "Scenes" / "test.md",
        title="Test Scene",
        type="scene",
        body="Test content",
        metadata={"media": ["Assets/Image/test.png"]},
    )
    
    manager.unlink_media_from_entity(entity, "Assets/Image/test.png")
    
    assert "media" not in entity.metadata


def test_get_entity_media(temp_project):
    """Test retrieving media linked to an entity."""
    manager = MediaManager(temp_project)
    
    # Create a test image file
    image_dir = manager.get_media_subdirectory("image")
    test_image = image_dir / "test.png"
    test_image.write_bytes(b"\x89PNG\r\n\x1a\n")
    
    # Create entity with media reference
    entity = StoryEntity(
        path=temp_project.project.root / "Scenes" / "test.md",
        title="Test Scene",
        type="scene",
        body="Test content",
        metadata={"media": ["Assets/Image/test.png"]},
    )
    
    media_files = manager.get_entity_media(entity)
    
    assert len(media_files) == 1
    assert media_files[0].filename == "test.png"
    assert media_files[0].category == "image"


def test_list_project_media(temp_project):
    """Test listing all media in project."""
    manager = MediaManager(temp_project)
    
    # Create test media files
    image_dir = manager.get_media_subdirectory("image")
    (image_dir / "test1.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (image_dir / "test2.jpg").write_bytes(b"\xff\xd8\xff\xe0")  # JPEG header
    
    audio_dir = manager.get_media_subdirectory("audio")
    (audio_dir / "test.mp3").write_bytes(b"ID3")
    
    # List all media
    all_media = manager.list_project_media()
    assert len(all_media) == 3
    
    # List by category
    images = manager.list_project_media("image")
    assert len(images) == 2
    assert all(m.category == "image" for m in images)
    
    audio = manager.list_project_media("audio")
    assert len(audio) == 1
    assert audio[0].category == "audio"


def test_delete_media(temp_project):
    """Test deleting a media file."""
    manager = MediaManager(temp_project)
    
    # Create test media
    image_dir = manager.get_media_subdirectory("image")
    test_image = image_dir / "test.png"
    test_image.write_bytes(b"\x89PNG\r\n\x1a\n")
    
    relative_path = "Assets/Image/test.png"
    assert (temp_project.project.root / relative_path).exists()
    
    # Delete media
    manager.delete_media(relative_path)
    
    assert not (temp_project.project.root / relative_path).exists()


def test_delete_nonexistent_media(temp_project):
    """Test that deleting nonexistent media raises FileNotFoundError."""
    manager = MediaManager(temp_project)
    
    with pytest.raises(FileNotFoundError):
        manager.delete_media("Assets/Image/nonexistent.png")


def test_media_file_exists_property(temp_project):
    """Test MediaFile.exists property."""
    manager = MediaManager(temp_project)
    
    # Create test image
    image_dir = manager.get_media_subdirectory("image")
    test_image = image_dir / "test.png"
    test_image.write_bytes(b"\x89PNG\r\n\x1a\n")
    
    media_file = MediaFile(
        path=test_image,
        category="image",
        filename="test.png",
        relative_path="Assets/Image/test.png",
    )
    
    assert media_file.exists is True
    
    # Delete file and check again
    test_image.unlink()
    assert media_file.exists is False


def test_extension_to_category_mapping():
    """Test that all media extensions are properly categorized."""
    for category, extensions in MEDIA_TYPES.items():
        for ext in extensions:
            assert EXTENSION_TO_CATEGORY[ext.lower()] == category


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
