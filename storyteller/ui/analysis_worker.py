from PySide6.QtCore import QObject, Signal
import logging

from storyteller.ai.models import (
    AIProvider,
    AIProviderError,
    AnalysisRequest,
    AnalysisResult,
)


class AnalysisWorker(QObject):
    LOGGER = logging.getLogger("storyteller.ai.worker")
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, provider: AIProvider, request: AnalysisRequest):
        super().__init__()
        self.provider = provider
        self.request = request

    def run(self) -> None:
        try:
            result: AnalysisResult = self.provider.analyze(self.request)
        except (AIProviderError, ValueError) as error:
            self.LOGGER.exception(
                "Story Coach worker failed: kind=%s",
                self.request.kind.value,
            )
            self.failed.emit(str(error))
            return
        self.LOGGER.info(
            "Story Coach worker completed: kind=%s findings=%d",
            self.request.kind.value,
            len(result.findings),
        )
        self.completed.emit(result)
