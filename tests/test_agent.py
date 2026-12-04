"""Tests for YentofiAgent orchestration, retries, JSON parsing, and session lifecycle."""

from __future__ import annotations

from pathlib import Path

import groq
import httpx
import pytest

from core.agent import (
    _FALLBACK_SESSION_GOAL,
    ConfigurationError,
    LLMError,
    YentofiAgent,
    extract_json_object,
)
from core.config import API_KEY_PLACEHOLDER, AgentConfig
from tests.conftest import FakeChoice, FakeGroqClient, FakeMessage, FakeResponse


def _make_httpx_request() -> httpx.Request:
    return httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")


def _make_httpx_response(status_code: int) -> httpx.Response:
    return httpx.Response(status_code=status_code, request=_make_httpx_request())


def test_agent_requires_valid_api_key(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("GROQ_API_KEY", API_KEY_PLACEHOLDER)
    with pytest.raises(ConfigurationError):
        YentofiAgent(profile_path=tmp_path / "profile.json")


@pytest.mark.parametrize(
    "raw,expected",
    [
        ('{"interests": ["AI"]}', {"interests": ["AI"]}),
        ('```json\n{"interests": ["Physics"]}\n```', {"interests": ["Physics"]}),
        ('```\n{"learning_style": "socratic"}\n```', {"learning_style": "socratic"}),
        (
            'Here is the extracted JSON:\n'
            '{"knowledge_domains": {"Math": "intermediate"}}\nThanks!',
            {"knowledge_domains": {"Math": "intermediate"}},
        ),
    ],
)
def test_extract_json_object_variants(raw: str, expected: dict) -> None:
    assert extract_json_object(raw) == expected


@pytest.mark.parametrize("bad", ["", "   ", "no json here", "[1, 2, 3]"])
def test_extract_json_object_rejects_invalid(bad: str) -> None:
    with pytest.raises(ValueError):
        extract_json_object(bad)


def test_start_session_chat_and_idempotent_end_session(tmp_path: Path) -> None:
    client = FakeGroqClient(
        [
            "Challenge the user's grasp of backpropagation gradients.",
            "Why do we need the chain rule here?",
            "What happens if an activation function has zero derivative?",
            (
                '```json\n'
                '{"interests": ["Deep Learning"], '
                '"knowledge_domains": {"Calculus": "intermediate"}}\n'
                '```'
            ),
        ]
    )
    agent = YentofiAgent(
        config=AgentConfig(api_key="gsk_test", profile_path=str(tmp_path / "profile.json")),
        client=client,
    )

    reply1 = agent.start_session("Explain backpropagation")
    assert reply1 == "Why do we need the chain rule here?"
    assert agent.session_goal == "Challenge the user's grasp of backpropagation gradients."

    reply2 = agent.chat("Because layers compose functions")
    assert "zero derivative" in reply2
    assert len(agent.history) == 4

    result1 = agent.end_session()
    assert result1["saved"] is True
    assert result1["updated"] is True
    assert agent.profile.data["session_count"] == 1
    assert agent.profile.data["knowledge_domains"] == {"Calculus": "intermediate"}

    # Second end_session call must be a no-op (no double counting or extra API calls).
    result2 = agent.end_session()
    assert result2["saved"] is False
    assert result2["reason"] == "already_ended"
    assert agent.profile.data["session_count"] == 1
    assert len(client.completions.calls) == 4


def test_failed_chat_does_not_corrupt_history(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("core.agent.time.sleep", lambda _: None)
    timeout_err = groq.APITimeoutError(request=_make_httpx_request())
    client = FakeGroqClient(
        [
            "Test goal",
            "First question?",
            timeout_err,
            timeout_err,
        ]
    )
    agent = YentofiAgent(
        config=AgentConfig(
            api_key="gsk_test",
            profile_path=str(tmp_path / "profile.json"),
            max_retries=1,
        ),
        client=client,
    )

    agent.start_session("Hello")
    with pytest.raises(LLMError):
        agent.chat("This fails")

    # History must still hold only the committed first turn.
    assert len(agent.history) == 2


def test_retries_transient_error_and_succeeds(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("core.agent.time.sleep", lambda _: None)
    rate_limit = groq.RateLimitError(
        message="rate limited",
        response=_make_httpx_response(429),
        body=None,
    )
    client = FakeGroqClient(
        [
            rate_limit,
            "Goal after retry",
            "Opening question?",
        ]
    )
    agent = YentofiAgent(
        config=AgentConfig(
            api_key="gsk_test",
            profile_path=str(tmp_path / "profile.json"),
            max_retries=2,
        ),
        client=client,
    )

    reply = agent.start_session("Let's study probability")
    assert reply == "Opening question?"
    assert agent.session_goal == "Goal after retry"


def test_goal_generation_falls_back_on_non_auth_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("core.agent.time.sleep", lambda _: None)
    conn_err = groq.APIConnectionError(request=_make_httpx_request())
    client = FakeGroqClient([conn_err, conn_err, "Fallback worked?"])
    agent = YentofiAgent(
        config=AgentConfig(
            api_key="gsk_test",
            profile_path=str(tmp_path / "profile.json"),
            max_retries=1,
        ),
        client=client,
    )

    reply = agent.start_session("Topic")
    assert reply == "Fallback worked?"
    assert agent.session_goal == _FALLBACK_SESSION_GOAL


def test_auth_error_is_not_retried(tmp_path: Path) -> None:
    auth_err = groq.AuthenticationError(
        message="invalid key",
        response=_make_httpx_response(401),
        body=None,
    )
    client = FakeGroqClient([auth_err])
    agent = YentofiAgent(
        config=AgentConfig(
            api_key="gsk_bad",
            profile_path=str(tmp_path / "profile.json"),
            max_retries=3,
        ),
        client=client,
    )

    with pytest.raises(LLMError, match="authentication"):
        agent.start_session("Hello")
    assert len(client.completions.calls) == 1


def test_end_session_fallback_when_response_format_rejected(tmp_path: Path) -> None:
    def reject_response_format(kwargs: dict) -> FakeResponse:
        if "response_format" in kwargs:
            raise TypeError("unexpected keyword argument 'response_format'")
        return FakeResponse(
            choices=[FakeChoice(message=FakeMessage(content='{"interests": ["Systems"]}'))]
        )

    client = FakeGroqClient(["Goal", "Question?", reject_response_format, reject_response_format])
    agent = YentofiAgent(
        config=AgentConfig(api_key="gsk_test", profile_path=str(tmp_path / "profile.json")),
        client=client,
    )
    agent.start_session("Systems design")
    result = agent.end_session()

    assert result["updated"] is True
    assert agent.profile.data["interests"] == ["Systems"]


def test_end_session_handles_unparseable_json_gracefully(tmp_path: Path) -> None:
    client = FakeGroqClient(["Goal", "Question?", "Sorry I forgot to output JSON"])
    agent = YentofiAgent(
        config=AgentConfig(api_key="gsk_test", profile_path=str(tmp_path / "profile.json")),
        client=client,
    )
    agent.start_session("Topic")
    result = agent.end_session()

    assert result["saved"] is False
    assert result["reason"] == "parse_error"
    assert agent.profile.data["session_count"] == 0
