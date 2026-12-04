import json

import pytest
import requests

from commitwise.core.generator import CommitMessageGenerator
from commitwise.core.validation import validate_suggestions
from commitwise.errors import (
    AIProviderConnectionError,
    AIProviderResponseInvalid,
    AIProviderTimeout,
)
from commitwise.providers.ollama import OllamaProvider
from commitwise.providers.openrouter import OpenRouterProvider


SUGGESTIONS = [
    "feat(auth): add email verification",
    "fix(auth): reject expired verification tokens",
    "test(auth): cover email verification flow",
]


class FakeResponse:
    status_code = 200

    def __init__(self, lines):
        self.lines = lines
        self.closed = False

    def iter_lines(self):
        for line in self.lines:
            yield line

    def close(self):
        self.closed = True


def test_validate_suggestions_requires_three_conventional_messages():
    assert validate_suggestions(SUGGESTIONS) == SUGGESTIONS

    with pytest.raises(ValueError):
        validate_suggestions(SUGGESTIONS[:2])

    with pytest.raises(ValueError):
        validate_suggestions(["just a message", *SUGGESTIONS[1:]])


def test_validate_suggestions_rejects_case_only_duplicates():
    suggestions = [
        "feat(auth): Add email verification",
        "feat(AUTH): add email verification",
        "test(auth): cover email verification flow",
    ]

    with pytest.raises(ValueError, match="three distinct"):
        validate_suggestions(suggestions)


def test_validate_suggestions_rejects_empty_description():
    suggestions = [
        "feat(auth): ",
        "fix(auth): reject expired verification tokens",
        "test(auth): cover email verification flow",
    ]

    with pytest.raises(ValueError, match="Invalid Conventional Commit"):
        validate_suggestions(suggestions)


def test_ollama_consumes_stream_and_collects_complete_json(monkeypatch):
    payload = json.dumps({"suggestions": SUGGESTIONS})
    fragments = [payload[:25], payload[25:60], payload[60:]]
    lines = [
        json.dumps({"message": {"content": part}, "done": False}).encode("utf-8")
        for part in fragments
    ]
    lines.append(json.dumps({"done": True}).encode("utf-8"))
    response = FakeResponse(lines)
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return response

    monkeypatch.setattr("commitwise.providers.ollama.requests.post", fake_post)
    provider = OllamaProvider("http://localhost:11434", "qwen2.5", 90)

    assert provider.generate("diff --git ...") == SUGGESTIONS
    assert captured["json"]["stream"] is True
    assert captured["stream"] is True
    # The connect timeout is fixed at 10s; read timeout follows config.
    assert captured["timeout"] == (10, 90)
    assert captured["json"]["options"]["temperature"] == 0.2
    assert response.closed is True


def test_ollama_incomplete_stream_is_retryable(monkeypatch):
    response = FakeResponse([
        json.dumps({"message": {"content": '{"suggestions": []}'}, "done": False}).encode()
    ])
    monkeypatch.setattr(
        "commitwise.providers.ollama.requests.post",
        lambda *args, **kwargs: response,
    )
    provider = OllamaProvider("http://localhost:11434", "qwen2.5", 90)

    with pytest.raises(AIProviderConnectionError):
        provider.generate("diff")


def test_ollama_timeout_is_translated(monkeypatch):
    def fake_post(*args, **kwargs):
        raise requests.exceptions.Timeout("read timed out")

    monkeypatch.setattr("commitwise.providers.ollama.requests.post", fake_post)
    provider = OllamaProvider("http://localhost:11434", "qwen2.5", 90)

    with pytest.raises(AIProviderTimeout):
        provider.generate("diff")


def test_openrouter_parses_chat_completion(monkeypatch):
    class Response:
        status_code = 200

        def json(self):
            return {
                "choices": [{
                    "message": {"content": json.dumps({"suggestions": SUGGESTIONS})}
                }]
            }

        def close(self):
            pass

    monkeypatch.setattr(
        "commitwise.providers.openrouter.requests.post",
        lambda *args, **kwargs: Response(),
    )
    provider = OpenRouterProvider(
        "https://openrouter.ai/api/v1", "test/model", "secret", 30
    )

    assert provider.generate("diff") == SUGGESTIONS


def test_generator_retries_timeout_then_returns_result():
    class Provider:
        def __init__(self):
            self.calls = 0

        def generate(self, diff):
            self.calls += 1
            if self.calls < 3:
                raise AIProviderTimeout("timeout")
            return SUGGESTIONS

    delays = []
    provider = Provider()
    generator = CommitMessageGenerator(provider, sleep=delays.append)

    assert generator.generate("diff") == SUGGESTIONS
    assert provider.calls == 3
    assert delays == [1.0, 2.0]


def test_generator_stops_after_three_transient_failures():
    class Provider:
        def generate(self, diff):
            raise AIProviderTimeout("timeout")

    delays = []
    generator = CommitMessageGenerator(Provider(), sleep=delays.append)

    with pytest.raises(AIProviderTimeout):
        generator.generate("diff")

    assert delays == [1.0, 2.0]


def test_invalid_model_output_is_not_retried():
    class Provider:
        def generate(self, diff):
            raise AIProviderResponseInvalid("bad JSON")

    calls = []

    def sleep(delay):
        calls.append(delay)

    with pytest.raises(AIProviderResponseInvalid):
        CommitMessageGenerator(Provider(), sleep=sleep).generate("diff")

    assert calls == []


def test_ollama_restarts_after_interrupted_stream_without_reusing_partial_output(monkeypatch):
    partial = FakeResponse([
        json.dumps({
            "message": {"content": '{"suggestions": ["feat(partial)'},
            "done": False,
        }).encode("utf-8")
    ])
    complete_payload = json.dumps({"suggestions": SUGGESTIONS})
    complete = FakeResponse([
        json.dumps({
            "message": {"content": complete_payload[:40]},
            "done": False,
        }).encode("utf-8"),
        json.dumps({
            "message": {"content": complete_payload[40:]},
            "done": False,
        }).encode("utf-8"),
        json.dumps({"done": True}).encode("utf-8"),
    ])
    responses = [partial, complete]
    calls = []

    def fake_post(*args, **kwargs):
        calls.append(kwargs)
        return responses.pop(0)

    monkeypatch.setattr("commitwise.providers.ollama.requests.post", fake_post)
    provider = OllamaProvider("http://localhost:11434", "qwen2.5", 90)

    result = CommitMessageGenerator(provider, sleep=lambda delay: None).generate("diff")

    assert result == SUGGESTIONS
    assert len(calls) == 2
    assert partial.closed is True
    assert complete.closed is True
