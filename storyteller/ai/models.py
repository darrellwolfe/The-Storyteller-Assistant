from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol


MAX_ANALYSIS_CONTEXT_CHARACTERS = 2_000_000
MAX_ANALYSIS_CONTEXT_CHUNK_CHARACTERS = 100_000


class AnalysisKind(str, Enum):
    CONTINUITY = "continuity"
    CHARACTER_CONSISTENCY = "character_consistency"
    PLOT_TRACKING = "plot_tracking"


class AIProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class AnalysisRequest:
    kind: AnalysisKind
    context: str
    question: str = ""

    def __post_init__(self) -> None:
        if not self.context.strip():
            raise ValueError("Analysis context cannot be empty.")
        if len(self.context) > MAX_ANALYSIS_CONTEXT_CHARACTERS:
            raise ValueError(
                "Analysis context exceeds "
                f"{MAX_ANALYSIS_CONTEXT_CHARACTERS:,} characters. "
                "Choose a narrower context scope."
            )


@dataclass(frozen=True)
class AnalysisFinding:
    topic: str
    observation: str
    evidence: str
    question: str


@dataclass(frozen=True)
class AnalysisResult:
    kind: AnalysisKind
    findings: tuple[AnalysisFinding, ...]


class AIProvider(Protocol):
    @property
    def display_name(self) -> str: ...

    def analyze(self, request: AnalysisRequest) -> AnalysisResult: ...
