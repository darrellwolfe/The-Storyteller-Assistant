from pathlib import Path

from storyteller.engine.spelling import (
    add_personal_word,
    add_project_word,
    check_spelling,
    load_dictionary,
    project_dictionary_path,
)


def test_spelling_finds_typo_and_suggests_correction():
    issues = check_spelling("The train arrved at dawn.")

    arrved = next((issue for issue in issues if issue.word == "arrved"), None)
    assert arrved is not None
    assert arrved.count == 1
    assert "arrived" in arrved.suggestions


def test_project_dictionary_suppresses_custom_word(tmp_path: Path):
    add_project_word(tmp_path, "velarion")
    issues_before = check_spelling("Velarion stood near the gate.", tmp_path)
    assert all(issue.word != "velarion" for issue in issues_before)

    path = project_dictionary_path(tmp_path)
    assert "velarion" in load_dictionary(path)
