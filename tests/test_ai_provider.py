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

    def request(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ):
        payload = json.loads(body.decode("utf-8")) if body else None
        self.request_data = (method, path, payload, headers)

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


def test_ollama_provider_uses_long_default_timeout_and_explains_timeout(monkeypatch):
    class TimeoutConnection(_FakeConnection):
        def getresponse(self):
            raise TimeoutError("timed out waiting for Ollama")

    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.http.client.HTTPConnection",
        TimeoutConnection,
    )

    provider = OllamaProvider("qwen2.5:7b")
    assert provider.timeout == 600.0
    with pytest.raises(AIProviderError, match="10 minutes"):
        provider.analyze(
            AnalysisRequest(AnalysisKind.CONTINUITY, "Selected story context")
        )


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


def test_ollama_provider_explains_missing_model(monkeypatch):
    _FakeConnection.response_status = 404
    _FakeConnection.response_body = json.dumps(
        {"error": "model 'llama3.2' not found, try pulling it first"}
    )
    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.http.client.HTTPConnection",
        _FakeConnection,
    )

    with pytest.raises(AIProviderError) as error:
        OllamaProvider("llama3.2").analyze(
            AnalysisRequest(AnalysisKind.CONTINUITY, "Story context")
        )

    assert "does not have the model" in str(error.value)
    assert "ollama pull llama3.2" in str(error.value)
    assert "HTTP 404" not in str(error.value)


def test_ollama_provider_lists_installed_model_names(monkeypatch):
    _FakeConnection.response_status = 200
    _FakeConnection.response_body = json.dumps(
        {
            "models": [
                {"name": "qwen2.5:7b"},
                {"name": "llama3.2"},
                {"name": ""},
                {"name": "llama3.2"},
            ]
        }
    )
    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.http.client.HTTPConnection",
        _FakeConnection,
    )

    assert OllamaProvider.list_installed_models() == ("llama3.2", "qwen2.5:7b")
    connection = _FakeConnection.instances[-1]
    assert connection.request_data[0] == "GET"
    assert connection.request_data[1] == "/api/tags"

def test_ensure_ollama_running_retries_after_start(monkeypatch):
    attempts = {"count": 0}

    def fake_list():
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise AIProviderError("Ollama is not responding.")
        return ("llama3.2",)

    monkeypatch.setattr(OllamaProvider, "list_installed_models", fake_list)
    monkeypatch.setattr(OllamaProvider, "_ollama_executable", lambda: None)
    monkeypatch.setattr(
        "storyteller.ai.ollama_provider.time.sleep",
        lambda _seconds: None,
    )

    assert OllamaProvider.ensure_ollama_running(timeout=1.0) == ("llama3.2",)
    assert attempts["count"] == 2


def test_analysis_request_accepts_optional_user_question():
    request = AnalysisRequest(
        AnalysisKind.CONTINUITY,
        "Selected story context",
        "Did the arrival happen before dawn?",
    )
    assert request.question == "Did the arrival happen before dawn?"


def test_analysis_prompt_includes_optional_user_question():
    prompt = build_system_prompt(
        AnalysisKind.CONTINUITY,
        "Did the arrival happen before dawn?",
    )
    assert "Did the arrival happen before dawn?" in prompt
    assert "evidence in the supplied story context" in prompt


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
