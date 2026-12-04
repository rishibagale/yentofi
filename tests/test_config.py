"""Tests for configuration loading and API key validation."""

from __future__ import annotations

import pytest

from core.config import (
    API_KEY_PLACEHOLDER,
    DEFAULT_MAX_HISTORY_MESSAGES,
    DEFAULT_MODEL,
    DEFAULT_REQUEST_TIMEOUT,
    AgentConfig,
    is_valid_api_key,
    validate_api_key,
)


def test_is_valid_api_key() -> None:
    assert not is_valid_api_key(None)
    assert not is_valid_api_key("")
    assert not is_valid_api_key("   ")
    assert not is_valid_api_key(API_KEY_PLACEHOLDER)
    assert is_valid_api_key("gsk_valid_example_123")
    assert is_valid_api_key("  gsk_padded  ")


def test_validate_api_key_strips_or_raises() -> None:
    assert validate_api_key("  gsk_123  ") == "gsk_123"
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        validate_api_key(API_KEY_PLACEHOLDER)


def test_agent_config_from_env_and_invalid_numeric_fallbacks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setenv("YENTOFI_MODEL", "llama-3.1-8b-instant")
    monkeypatch.setenv("YENTOFI_MAX_HISTORY_MESSAGES", "not-a-number")
    monkeypatch.setenv("YENTOFI_REQUEST_TIMEOUT", "-10")

    cfg = AgentConfig.from_env(profile_path="custom/profile.json")
    assert cfg.api_key == "gsk_test_key"
    assert cfg.model == "llama-3.1-8b-instant"
    assert cfg.profile_path == "custom/profile.json"
    assert cfg.max_history_messages == DEFAULT_MAX_HISTORY_MESSAGES
    assert cfg.request_timeout == DEFAULT_REQUEST_TIMEOUT


def test_agent_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.delenv("YENTOFI_MODEL", raising=False)
    monkeypatch.delenv("YENTOFI_MAX_HISTORY_MESSAGES", raising=False)
    monkeypatch.delenv("YENTOFI_REQUEST_TIMEOUT", raising=False)

    cfg = AgentConfig.from_env()
    assert cfg.model == DEFAULT_MODEL
    assert cfg.max_history_messages == DEFAULT_MAX_HISTORY_MESSAGES
    assert cfg.request_timeout == DEFAULT_REQUEST_TIMEOUT
