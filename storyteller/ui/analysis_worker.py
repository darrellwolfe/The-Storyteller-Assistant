from PySide6.QtCore import QObject, Signal

from storyteller.ai.models import (
    AIProvider,
    AIProviderError,
    AnalysisRequest,
    AnalysisResult,
)


class AnalysisWorker(QObject):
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
            self.failed.emit(str(error))
            return
        self.completed.emit(result)
