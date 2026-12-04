"""Central configuration and environment validation for Yentofi."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

logger = logging.getLogger(__name__)

API_KEY_PLACEHOLDER = "your_groq_api_key_here"
DEFAULT_MODEL = "llama-3.3-70b-versatile"
RECOMMENDED_MODELS: tuple[str, ...] = (
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
)
DEFAULT_PROFILE_PATH = "memory/user_profile.json"
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 1024
DEFAULT_MAX_HISTORY_MESSAGES = 40
DEFAULT_REQUEST_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2


def is_valid_api_key(api_key: str | None) -> bool:
    """Return True if *api_key* is a non-empty, non-placeholder string."""
    if not isinstance(api_key, str):
        return False
    cleaned = api_key.strip()
    return bool(cleaned) and cleaned != API_KEY_PLACEHOLDER


def validate_api_key(api_key: str | None) -> str:
    """Validate and return a stripped Groq API key, raising ``ValueError`` otherwise."""
    if not is_valid_api_key(api_key):
        raise ValueError(
            "GROQ_API_KEY is missing or still set to the placeholder value. "
            "Copy .env.example to .env and set a valid key from https://console.groq.com."
        )
    return api_key.strip()  # type: ignore[union-attr]


def _parse_positive_int(raw: str | None, default: int, name: str) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
        if value <= 0:
            raise ValueError("must be positive")
        return value
    except ValueError:
        logger.warning("Invalid %s=%r; falling back to %d.", name, raw, default)
        return default


def _parse_positive_float(raw: str | None, default: float, name: str) -> float:
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
        if value <= 0:
            raise ValueError("must be positive")
        return value
    except ValueError:
        logger.warning("Invalid %s=%r; falling back to %.1f.", name, raw, default)
        return default


@dataclass(frozen=True)
class AgentConfig:
    """Runtime settings for :class:`core.agent.YentofiAgent`."""

    api_key: str
    model: str = DEFAULT_MODEL
    profile_path: str = DEFAULT_PROFILE_PATH
    temperature: float = DEFAULT_TEMPERATURE
    max_tokens: int = DEFAULT_MAX_TOKENS
    max_history_messages: int = DEFAULT_MAX_HISTORY_MESSAGES
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT
    max_retries: int = DEFAULT_MAX_RETRIES

    @classmethod
    def from_env(
        cls,
        *,
        api_key: str | None = None,
        model: str | None = None,
        profile_path: str | None = None,
    ) -> AgentConfig:
        """Build an ``AgentConfig`` from environment variables with optional overrides."""
        resolved_key = validate_api_key(
            api_key if api_key is not None else os.environ.get("GROQ_API_KEY")
        )
        resolved_model = (
            model if model is not None else os.environ.get("YENTOFI_MODEL", DEFAULT_MODEL)
        ).strip() or DEFAULT_MODEL
        resolved_profile = (
            profile_path
            if profile_path is not None
            else os.environ.get("YENTOFI_PROFILE_PATH", DEFAULT_PROFILE_PATH)
        ).strip() or DEFAULT_PROFILE_PATH

        return cls(
            api_key=resolved_key,
            model=resolved_model,
            profile_path=resolved_profile,
            max_history_messages=_parse_positive_int(
                os.environ.get("YENTOFI_MAX_HISTORY_MESSAGES"),
                DEFAULT_MAX_HISTORY_MESSAGES,
                "YENTOFI_MAX_HISTORY_MESSAGES",
            ),
            request_timeout=_parse_positive_float(
                os.environ.get("YENTOFI_REQUEST_TIMEOUT"),
                DEFAULT_REQUEST_TIMEOUT,
                "YENTOFI_REQUEST_TIMEOUT",
            ),
        )
