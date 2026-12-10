from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
from functools import lru_cache

from spellchecker import SpellChecker


WORD_PATTERN = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")


@dataclass(frozen=True)
class SpellingIssue:
    word: str
    count: int
    suggestions: tuple[str, ...]


def personal_dictionary_path() -> Path:
    return Path.home() / ".storyteller" / "dictionary.txt"


def project_dictionary_path(project_root: Path) -> Path:
    return project_root.resolve() / ".storyteller" / "dictionary.txt"


def load_dictionary(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    try:
        return {
            line.strip().casefold()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
    except OSError:
        return set()


def add_project_word(project_root: Path, word: str) -> None:
    word = word.strip().casefold()
    if not word:
        return
    path = project_dictionary_path(project_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    words = load_dictionary(path)
    words.add(word)
    path.write_text(
        "\n".join(sorted(words)) + "\n",
        encoding="utf-8",
    )


def add_personal_word(word: str) -> None:
    word = word.strip().casefold()
    if not word:
        return
    path = personal_dictionary_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    words = load_dictionary(path)
    words.add(word)
    path.write_text(
        "\n".join(sorted(words)) + "\n",
        encoding="utf-8",
    )


def strip_markdown(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            text = parts[2]
    return re.sub(r"`[^`]*`", " ", text)


def check_spelling(
    text: str,
    project_root: Path | None = None,
) -> tuple[SpellingIssue, ...]:
    personal_words = load_dictionary(personal_dictionary_path())
    project_words = (
        load_dictionary(project_dictionary_path(project_root))
        if project_root is not None
        else set()
    )
    return _check_spelling_cached(
        text,
        tuple(sorted(personal_words)),
        tuple(sorted(project_words)),
    )


@lru_cache(maxsize=32)
def _check_spelling_cached(
    text: str,
    personal_words: tuple[str, ...],
    project_words: tuple[str, ...],
) -> tuple[SpellingIssue, ...]:
    words = [
        match.group(0).strip("’").casefold()
        for match in WORD_PATTERN.finditer(strip_markdown(text))
        if len(match.group(0)) > 2
    ]
    spell = SpellChecker(language="en")
    spell.word_frequency.load_words(set(personal_words) | set(project_words))
    unknown = spell.unknown(words)
    counts = Counter(word for word in words if word in unknown)
    return tuple(
        SpellingIssue(
            word=word,
            count=count,
            suggestions=tuple(sorted(spell.candidates(word) or set())[:5]),
        )
        for word, count in sorted(
            counts.items(),
            key=lambda item: (-item[1], item[0]),
        )
    )
