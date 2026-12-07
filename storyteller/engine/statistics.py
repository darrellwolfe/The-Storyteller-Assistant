from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import math
import re

from storyteller.models.project import StoryEntity


WORD_PATTERN = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)
SENTENCE_PATTERN = re.compile(r"[.!?]+(?:\s+|$)")


@dataclass(frozen=True)
class TextStatistics:
    word_count: int
    character_count: int
    character_count_without_whitespace: int
    paragraph_count: int
    sentence_count: int
    average_paragraph_length: float
    average_sentence_length: float
    common_words: tuple[tuple[str, int], ...]
    reading_time_minutes: float

    @property
    def characters(self) -> int:
        return self.character_count

    @property
    def characters_without_whitespace(self) -> int:
        return self.character_count_without_whitespace

    @property
    def paragraphs(self) -> int:
        return self.paragraph_count

    @property
    def sentences(self) -> int:
        return self.sentence_count


@dataclass(frozen=True)
class ManuscriptStatistics:
    text: TextStatistics
    scene_count: int
    target_word_count: int | None
    completion_percentage: float
    remaining_word_count: int

    @property
    def word_count(self) -> int:
        return self.text.word_count


def calculate_text_statistics(text: str) -> TextStatistics:
    words = WORD_PATTERN.findall(text)
    normalized_words = [word.casefold() for word in words]
    word_count = len(normalized_words)
    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text.strip())
        if paragraph.strip()
    ]
    if text.strip() and not paragraphs:
        paragraphs = [text.strip()]

    sentences = [
        sentence.strip()
        for sentence in re.split(r"[.!?]+(?:\s+|$)", text.strip())
        if sentence.strip()
    ]
    sentence_count = len(sentences)

    if paragraphs:
        paragraph_lengths = [
            len(WORD_PATTERN.findall(paragraph)) for paragraph in paragraphs
        ]
        average_paragraph_length = sum(paragraph_lengths) / len(paragraph_lengths)
    else:
        average_paragraph_length = 0.0

    if sentences:
        sentence_lengths = [len(WORD_PATTERN.findall(sentence)) for sentence in sentences]
        average_sentence_length = sum(sentence_lengths) / len(sentence_lengths)
    else:
        average_sentence_length = 0.0

    common_words = tuple(Counter(normalized_words).most_common(20))
    reading_time_minutes = word_count / 250.0
    return TextStatistics(
        word_count=word_count,
        character_count=len(text),
        character_count_without_whitespace=len(re.sub(r"\s", "", text)),
        paragraph_count=len(paragraphs),
        sentence_count=sentence_count,
        average_paragraph_length=round(average_paragraph_length, 2),
        average_sentence_length=round(average_sentence_length, 2),
        common_words=common_words,
        reading_time_minutes=round(reading_time_minutes, 2),
    )


def calculate_scene_statistics(entity: StoryEntity) -> TextStatistics:
    return calculate_text_statistics(entity.body)


def calculate_manuscript_statistics(
    entities: list[StoryEntity],
    target_word_count: int | None = None,
) -> ManuscriptStatistics:
    scenes = [
        entity
        for entity in entities
        if entity.type.strip().casefold() in {"scene", "scenes"}
    ]
    manuscript_text = "\n\n".join(
        scene.body.strip()
        for scene in sorted(
            scenes,
            key=lambda entity: (
                entity.metadata.get("story_day")
                if isinstance(entity.metadata.get("story_day"), (int, float))
                else math.inf,
                entity.metadata.get("sort_order")
                if isinstance(entity.metadata.get("sort_order"), int)
                else math.inf,
                entity.title.casefold(),
                str(entity.path),
            ),
        )
        if scene.body.strip()
    )
    text_statistics = calculate_text_statistics(manuscript_text)
    normalized_target = (
        max(0, int(target_word_count))
        if target_word_count is not None
        else None
    )
    if normalized_target:
        completion = min(
            100.0,
            (text_statistics.word_count / normalized_target) * 100.0,
        )
        remaining = max(0, normalized_target - text_statistics.word_count)
    else:
        completion = 0.0
        remaining = 0
    return ManuscriptStatistics(
        text=text_statistics,
        scene_count=len(scenes),
        target_word_count=normalized_target,
        completion_percentage=round(completion, 2),
        remaining_word_count=remaining,
    )
