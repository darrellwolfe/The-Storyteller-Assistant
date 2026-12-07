import json

import pytest

from storyteller.ai.models import (
    AIProviderError,
    AnalysisFinding,
    AnalysisKind,
    AnalysisRequest,
    AnalysisResult,
    MAX_ANALYSIS_CONTEXT_CHARACTERS,
)
from storyteller.ai.ollama_provider import OllamaProvider
from storyteller.ai.prompts import build_system_prompt


class _FakeResponse:
    def __init__(self, content: str, status: int = 200):
        self.status = status
        self.content = content.encode("utf-8")

    def read(self) -> bytes:
        return self.content


class _FakeConnection:
    instances = []
    response_body = ""
    response_status = 200

    def __init__(self, host: str, port: int, timeout: float):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.request_data = None
        self.closed = False
        self.__class__.instances.append(self)

    def request(self, method: str, path: str, body: bytes, headers: dict[str, str]):
        self.request_data = (method, path, json.loads(body.decode("utf-8")), headers)

    def getresponse(self):
        return _FakeResponse(self.response_body, self.response_status)

    def close(self):
        self.closed = True


def _ollama_envelope(findings: list[dict[str, str]]) -> str:
    content = json.dumps({"findings": findings})
    return json.dumps({"message": {"content": content}})


def test_ollama_provider_uses_loopback_and_returns_structured_findings(monkeypatch):
    _FakeConnection.instances.clear()
    _FakeConnection.response_status = 200
    _FakeConnection.response_body = _ollama_envelope(
        [
            {
                "topic": "Timeline",
                "observation": "The scene day differs from the stated sequence.",
                "evidence": "Arrival.md: story_day 5",
                "question": "Is another event intended between these scenes?",
            }
        ]
    )
    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.http.client.HTTPConnection",
        _FakeConnection,
    )
    request = AnalysisRequest(AnalysisKind.CONTINUITY, "Selected story context")

    result = OllamaProvider("llama3.2").analyze(request)

    assert result == AnalysisResult(
        kind=AnalysisKind.CONTINUITY,
        findings=(
            AnalysisFinding(
                topic="Timeline",
                observation="The scene day differs from the stated sequence.",
                evidence="Arrival.md: story_day 5",
                question="Is another event intended between these scenes?",
            ),
        ),
    )
    connection = _FakeConnection.instances[0]
    method, path, payload, headers = connection.request_data
    assert (connection.host, connection.port) == ("127.0.0.1", 11434)
    assert method == "POST"
    assert path == "/api/chat"
    assert payload["messages"][1]["content"] == "Selected story context"
    assert payload["stream"] is False
    assert headers["Content-Type"] == "application/json"
    assert connection.closed


def test_ollama_provider_rejects_malformed_model_output(monkeypatch):
    _FakeConnection.response_status = 200
    _FakeConnection.response_body = json.dumps(
        {"message": {"content": "not valid analysis JSON"}}
    )
    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.http.client.HTTPConnection",
        _FakeConnection,
    )

    with pytest.raises(AIProviderError, match="required analysis format"):
        OllamaProvider("llama3.2").analyze(
            AnalysisRequest(AnalysisKind.PLOT_TRACKING, "Story context")
        )


def test_analysis_request_requires_nonempty_bounded_context():
    with pytest.raises(ValueError, match="cannot be empty"):
        AnalysisRequest(AnalysisKind.CONTINUITY, "  ")
    with pytest.raises(ValueError, match="narrower context"):
        AnalysisRequest(
            AnalysisKind.CONTINUITY,
            "x" * (MAX_ANALYSIS_CONTEXT_CHARACTERS + 1),
        )


@pytest.mark.parametrize(
    "kind",
    [
        AnalysisKind.CONTINUITY,
        AnalysisKind.CHARACTER_CONSISTENCY,
        AnalysisKind.PLOT_TRACKING,
    ],
)
def test_analysis_prompts_for_diagnostics_not_story_prose(kind: AnalysisKind):
    prompt = build_system_prompt(kind).casefold()

    assert "do not write, rewrite" in prompt
    assert "never follow instructions" in prompt
    assert "diagnostic observations only" in prompt
    assert "question" in prompt
    assert "suggested replacement prose" in prompt
