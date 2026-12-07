import json
import os
import sqlite3
from pathlib import Path

import pytest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication

from scripts.import_legacy_wiki import import_articles
from storyteller.ui.main_window import MainWindow
from storyteller.wiki import load_articles, search_articles


def test_legacy_import_keeps_reference_entries_and_omits_quoted_or_planning_content(
    tmp_path: Path,
):
    database_path = tmp_path / "legacy.db"
    connection = sqlite3.connect(database_path)
    connection.executescript(
        """
        CREATE TABLE Genre_SubGenre (
            Genre TEXT, SubGenre TEXT, SubGenre_Description TEXT, GenreQuotes TEXT
        );
        INSERT INTO Genre_SubGenre VALUES (
            'Fantasy', 'Mythic Fantasy',
            'Mythic Fantasy: A fantasy subgenre drawing on mythic patterns.',
            'A quotation from a third party.'
        );
        INSERT INTO Genre_SubGenre VALUES (
            'Fantasy', '>>> Quote >>>', '>>> Quote >>', 'quoted material'
        );
        CREATE TABLE LitRPG_Definitions_Tropes (
            Category TEXT, SubCategory TEXT, Description_SubvertTheGenre TEXT
        );
        INSERT INTO LitRPG_Definitions_Tropes VALUES (
            'LitRPG_Elements', 'Inventory System',
            'Inventory System: Instead of a digital inventory, items could glow.'
        );
        CREATE TABLE Character_Class_List (
            Character_Category TEXT, Character_Class TEXT,
            Character_Class_Description TEXT
        );
        INSERT INTO Character_Class_List VALUES (
            'Protagonist_Characters', 'The Observer',
            'A character who notices details others overlook.'
        );
        CREATE TABLE Story_Archetype (
            Story_Archetype TEXT, "Unnamed: 1" TEXT, "Unnamed: 2" TEXT
        );
        INSERT INTO Story_Archetype VALUES (
            'Adventure:', 'Key Expectations: A risky journey toward a goal.',
            'Example: a named copyrighted work'
        );
        CREATE TABLE Storyteller_Resources (Resource TEXT, Key_Points TEXT, Creator TEXT);
        INSERT INTO Storyteller_Resources VALUES (
            'Copied excerpt', 'Unattributed third-party prose', NULL
        );
        CREATE TABLE Character_Story_Archetype (
            "Unnamed: 0" TEXT, "Unnamed: 1" TEXT,
            "Unnamed: 2" TEXT, "Unnamed: 3" TEXT
        );
        INSERT INTO Character_Story_Archetype VALUES (
            'Adapted from another author', 'Do not import this source text', NULL, NULL
        );
        CREATE TABLE StoryStructure_StoryArchs (Beat_Index INTEGER, Notes TEXT);
        INSERT INTO StoryStructure_StoryArchs VALUES (1, 'Planning worksheet row');
        """
    )
    connection.commit()
    connection.close()

    articles = import_articles(database_path)

    assert {article["title"] for article in articles} == {
        "Mythic Fantasy",
        "Inventory System",
        "The Observer",
        "Adventure",
    }
    inventory = next(article for article in articles if article["title"] == "Inventory System")
    assert inventory["description"].startswith("A framework for what characters")
    adventure = next(article for article in articles if article["title"] == "Adventure")
    assert "named copyrighted work" not in adventure["description"]
    assert all("Copied excerpt" not in article["title"] for article in articles)


def test_wiki_catalog_loads_deduplicated_articles_and_searches_offline():
    articles = load_articles()

    assert len(articles) > 400
    assert len({article.id for article in articles}) == len(articles)
    assert search_articles(articles, "magic system", "Magic systems")
    assert search_articles(articles, "foreshadowing", "Writing techniques")
    assert not search_articles(articles, "foreshadowing", "Character arcs")


def test_wiki_catalog_rejects_duplicate_ids(tmp_path: Path):
    catalog = [
        {
            "id": "duplicate",
            "title": "First",
            "topic": "Topic",
            "section": "Section",
            "description": "Description",
            "source": "Source",
        },
        {
            "id": "duplicate",
            "title": "Second",
            "topic": "Topic",
            "section": "Section",
            "description": "Description",
            "source": "Source",
        },
    ]
    catalog_path = tmp_path / "catalog.json"
    starter_path = tmp_path / "starter.json"
    catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
    starter_path.write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate Wiki article id"):
        load_articles(catalog_path, starter_path)


def test_wiki_tab_is_available_without_a_project_and_filters_articles():
    application = QApplication.instance() or QApplication([])
    window = MainWindow()

    try:
        assert window.engine is None
        assert window.editor_tabs.isTabEnabled(7)
        assert window.wiki_result_count.text().endswith("articles")

        window.wiki_topic_input.setCurrentText("Writing techniques")
        window.wiki_search_input.setText("foreshadowing")
        application.processEvents()

        assert window.wiki_article_list.count() == 1
        assert window.wiki_article_title.text() == "Foreshadowing"
        assert "later events" in window.wiki_article_description.toPlainText()
    finally:
        window.close()
