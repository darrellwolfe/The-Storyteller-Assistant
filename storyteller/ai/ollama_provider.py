from __future__ import annotations

import http.client
import json

from storyteller.ai.models import (
    AIProviderError,
    AnalysisFinding,
    AnalysisKind,
    AnalysisRequest,
    AnalysisResult,
    MAX_ANALYSIS_CONTEXT_CHUNK_CHARACTERS,
)
from storyteller.ai.prompts import build_system_prompt


_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "observation": {"type": "string"},
                    "evidence": {"type": "string"},
                    "question": {"type": "string"},
                },
                "required": ["topic", "observation", "evidence", "question"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["findings"],
    "additionalProperties": False,
}


def split_analysis_context(
    context: str,
    max_characters: int = MAX_ANALYSIS_CONTEXT_CHUNK_CHARACTERS,
) -> tuple[str, ...]:
    if len(context) <= max_characters:
        return (context,)

    chunks: list[str] = []
    sections = context.split("\n## ")
    prefix = sections.pop(0)
    current = prefix

    for section in sections:
        part = "\n## " + section
        if len(current) + len(part) <= max_characters:
            current += part
            continue
        if current.strip():
            chunks.append(current.strip())
        if len(part) <= max_characters:
            current = part.lstrip()
            continue

        words = part.split()
        current = ""
        for word in words:
            addition = word if not current else " " + word
            if len(current) + len(addition) <= max_characters:
                current += addition
            else:
                if current:
                    chunks.append(current)
                current = word
    if current.strip():
        chunks.append(current.strip())
    return tuple(chunks)


class OllamaProvider:
    def __init__(self, model: str, timeout: float = 90.0):
        self.model = model.strip()
        if not self.model:
            raise ValueError("Enter an Ollama model name.")
        if timeout <= 0:
            raise ValueError("Ollama timeout must be greater than zero.")
        self.timeout = timeout

    @property
    def display_name(self) -> str:
        return f"Ollama (local) - {self.model}"

    @staticmethod
    def list_installed_models(timeout: float = 5.0) -> tuple[str, ...]:
        if timeout <= 0:
            raise ValueError("Ollama timeout must be greater than zero.")
        connection = http.client.HTTPConnection(
            "127.0.0.1",
            11434,
            timeout=timeout,
        )
        try:
            connection.request("GET", "/api/tags")
            response = connection.getresponse()
            response_body = response.read()
            if response.status != 200:
                raise AIProviderError(
                    "Ollama is running, but Storyteller could not read its installed models."
                )
        except (OSError, http.client.HTTPException) as error:
            raise AIProviderError(
                "Ollama is not responding on this computer. Start the Ollama app, "
                "then choose Check Ollama Setup again."
            ) from error
        finally:
            connection.close()

        try:
            response_data = json.loads(response_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise AIProviderError(
                "Ollama returned an unreadable list of installed models."
            ) from error
        if not isinstance(response_data, dict) or not isinstance(
            response_data.get("models"), list
        ):
            raise AIProviderError("Ollama did not return a valid model list.")
        return tuple(
            sorted(
                {
                    name
                    for item in response_data["models"]
                    if isinstance(item, dict)
                    and isinstance((name := item.get("name")), str)
                    and name.strip()
                },
                key=str.casefold,
            )
        )

    def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        merged: list[AnalysisFinding] = []
        seen: set[tuple[str, str, str, str]] = set()
        chunks = split_analysis_context(request.context)
        for chunk in chunks:
            result = self._analyze_chunk(request.kind, chunk)
            for finding in result.findings:
                identity = (
                    finding.topic,
                    finding.observation,
                    finding.evidence,
                    finding.question,
                )
                if identity not in seen:
                    seen.add(identity)
                    merged.append(finding)
        return AnalysisResult(kind=request.kind, findings=tuple(merged))

    def _analyze_chunk(
        self,
        kind: AnalysisKind,
        context: str,
    ) -> AnalysisResult:
        payload = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": build_system_prompt(kind)},
                    {"role": "user", "content": context},
                ],
                "stream": False,
                "format": _RESPONSE_SCHEMA,
            },
            ensure_ascii=False,
        )
        connection = http.client.HTTPConnection("127.0.0.1", 11434, timeout=self.timeout)
        try:
            connection.request(
                "POST",
                "/api/chat",
                body=payload.encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            response = connection.getresponse()
            response_body = response.read()
            if response.status != 200:
                details = response_body.decode("utf-8", errors="replace")[:500]
                if response.status == 404 and (
                    "not found" in details.casefold()
                    or "model" in details.casefold()
                ):
                    raise AIProviderError(
                        f'Ollama does not have the model "{self.model}" installed. '
                        f'In a terminal, run: ollama pull {self.model}. Then return '
                        "here and choose Check Ollama Setup."
                    )
                raise AIProviderError(
                    f"Local Ollama could not finish the analysis (HTTP {response.status}). "
                    "Check Ollama, then try again."
                )
        except (OSError, http.client.HTTPException) as error:
            raise AIProviderError(
                "Could not reach Ollama at 127.0.0.1:11434. "
                "Start Ollama locally and verify the selected model is available."
            ) from error
        finally:
            connection.close()

        try:
            response_data = json.loads(response_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise AIProviderError("Ollama returned an invalid JSON response.") from error

        if not isinstance(response_data, dict):
            raise AIProviderError("Ollama returned an unexpected response shape.")
        message = response_data.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise AIProviderError("Ollama response did not contain analysis content.")

        try:
            result_data = json.loads(message["content"])
        except json.JSONDecodeError as error:
            raise AIProviderError(
                "The model response did not match the required analysis format."
            ) from error
        if not isinstance(result_data, dict) or not isinstance(
            result_data.get("findings"), list
        ):
            raise AIProviderError("The model response did not contain a findings list.")

        findings = tuple(self._parse_finding(item) for item in result_data["findings"])
        return AnalysisResult(kind=kind, findings=findings)

    @staticmethod
    def _parse_finding(value: object) -> AnalysisFinding:
        if not isinstance(value, dict):
            raise AIProviderError("The model returned a malformed finding.")
        fields = ("topic", "observation", "evidence", "question")
        if any(not isinstance(value.get(field), str) for field in fields):
            raise AIProviderError("The model returned a finding with invalid fields.")
        finding = AnalysisFinding(
            topic=value["topic"].strip(),
            observation=value["observation"].strip(),
            evidence=value["evidence"].strip(),
            question=value["question"].strip(),
        )
        if not all(
            (finding.topic, finding.observation, finding.evidence, finding.question)
        ):
            raise AIProviderError("The model returned an incomplete finding.")
        return finding
