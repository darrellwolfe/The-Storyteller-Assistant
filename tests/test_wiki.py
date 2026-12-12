import json
import os
import sqlite3
from pathlib import Path

import pytest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication

from scripts.import_legacy_wiki import import_articles
from storyteller.ui.main_window import MainWindow
from storyteller.wiki import article_folder, load_articles, search_articles


def test_project_story_wiki_is_separate_from_writer_reference(tmp_path: Path):
    application = QApplication.instance() or QApplication([])
    from storyteller.engine.story_engine import StoryEngine

    project = StoryEngine.create_project(tmp_path / "Novel")
    engine = StoryEngine(project)
    character = engine.create_entity("character", "Sarah")
    character.body = "A careful observer."
    engine.save_entity(character)

    window = MainWindow()
    try:
        window.open_project_instance(project.root)
        tab_names = [
            window.editor_tabs.tabText(index)
            for index in range(window.editor_tabs.count())
        ]
        assert "Story Wiki" in tab_names
        assert "Writer Reference" in tab_names
        assert "Wiki" not in tab_names

        window.refresh_story_wiki()
        window.story_wiki_search_input.setText("Sarah")
        window.refresh_story_wiki()
        application.processEvents()

        assert window.story_wiki_entity_path == character.path
        assert window.story_wiki_page_title.text() == "Sarah"
        assert "A careful observer." in window.story_wiki_body.toPlainText()

        window.story_wiki_body.setPlainText("Sarah keeps a detailed journal.")
        window.save_story_wiki_page()
        application.processEvents()
        assert engine.parser.parse(character.path).body == "Sarah keeps a detailed journal."
    finally:
        window.close()
        engine.close()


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
    fantasy_characters = search_articles(articles, "Fantasy Characters")
    assert fantasy_characters
    assert all(article_folder(article) == "Fantasy Characters" for article in fantasy_characters)
    assert search_articles(articles, "Plot Arc Types")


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
        assert window.editor_tabs.isTabEnabled(8)
        assert window.wiki_result_count.text().endswith("articles")
        assert window.wiki_article_title.text() == "Select a reference article"

        def find_child(parent, label: str):
            return next(
                (
                    parent.child(index)
                    for index in range(parent.childCount())
                    if parent.child(index).text(0).startswith(label)
                ),
                None,
            )

        def find_folder(label: str):
            for index in range(window.wiki_folder_tree.topLevelItemCount()):
                item = window.wiki_folder_tree.topLevelItem(index)
                if item is not None and item.text(0).startswith(label):
                    return item
            return None

        folders = {
            item.text(0).split(" (", 1)[0]
            for index in range(window.wiki_folder_tree.topLevelItemCount())
            if (item := window.wiki_folder_tree.topLevelItem(index)) is not None
        }
        assert {"Character Arcs", "Fantasy Characters", "Plot Arc Types"} <= folders

        fantasy_folder = find_folder("Fantasy Characters")
        assert fantasy_folder is not None
        assert find_child(fantasy_folder, "Race Species") is not None

        window.wiki_search_input.setText("foreshadowing")
        application.processEvents()

        writing_folder = find_folder("Writing Techniques")
        assert writing_folder is not None
        structure_folder = find_child(writing_folder, "Structure and expectation")
        assert structure_folder is not None
        article_item = find_child(structure_folder, "Foreshadowing")
        assert article_item is not None
        window.wiki_folder_tree.setCurrentItem(article_item)
        application.processEvents()

        assert window.wiki_result_count.text() == "1 reference article"
        assert window.wiki_article_title.text() == "Foreshadowing"
        assert "later events" in window.wiki_article_description.toPlainText()
        assert window.wiki_article_description.font().pointSize() >= 16
    finally:
        window.close()
