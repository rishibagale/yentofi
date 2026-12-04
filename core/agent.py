"""Main Yentofi agent orchestrating Groq LLM calls, sessions, and profile updates."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any

import groq
from groq import Groq

from core.config import DEFAULT_MODEL, DEFAULT_PROFILE_PATH, AgentConfig
from core.prompts import (
    format_extraction_prompt,
    format_goal_prompt,
    format_system_prompt,
)
from core.session import Session
from memory.profile import UserProfile

logger = logging.getLogger(__name__)

_FALLBACK_SESSION_GOAL = (
    "Explore the user's thinking on their opening topic and surface one core conceptual gap."
)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)

_TRANSIENT_ERRORS: tuple[type[BaseException], ...] = (
    groq.RateLimitError,
    groq.APIConnectionError,
    groq.APITimeoutError,
    groq.InternalServerError,
    TimeoutError,
    ConnectionError,
)
_AUTH_ERRORS: tuple[type[BaseException], ...] = (
    groq.AuthenticationError,
    groq.PermissionDeniedError,
)


class YentofiError(Exception):
    """Base exception for Yentofi agent failures."""


class ConfigurationError(YentofiError):
    """Raised when required configuration or credentials are missing or invalid."""


class LLMError(YentofiError):
    """Raised when an LLM request fails or returns unusable output."""


def extract_json_object(raw: str) -> dict[str, Any]:
    """Extract and parse a JSON object from raw LLM output.

    Handles plain JSON, Markdown code fences (with or without ``json`` tag),
    and prose surrounding a JSON object.
    """
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Cannot extract JSON from an empty response.")

    text = raw.strip()
    candidates = [text]

    fenced_match = _CODE_FENCE_RE.search(text)
    if fenced_match:
        candidates.insert(0, fenced_match.group(1).strip())

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    decoder = json.JSONDecoder()
    for candidate in candidates:
        idx = 0
        while idx < len(candidate):
            brace_pos = candidate.find("{", idx)
            if brace_pos == -1:
                break
            try:
                parsed, _ = decoder.raw_decode(candidate, brace_pos)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
            idx = brace_pos + 1

    raise ValueError("No valid JSON object found in LLM response.")


class YentofiAgent:
    """Adaptive Socratic companion backed by Groq inference and local profile memory."""

    def __init__(
        self,
        config: AgentConfig | None = None,
        *,
        client: Any | None = None,
        profile: UserProfile | None = None,
        profile_path: str | Path | None = None,
    ) -> None:
        if config is None:
            if client is None:
                try:
                    config = AgentConfig.from_env(
                        profile_path=str(profile_path) if profile_path is not None else None
                    )
                except ValueError as exc:
                    raise ConfigurationError(str(exc)) from exc
            else:
                config = AgentConfig(
                    api_key=os.environ.get("GROQ_API_KEY") or "injected-test-client",
                    model=os.environ.get("YENTOFI_MODEL", DEFAULT_MODEL),
                    profile_path=(
                        str(profile_path) if profile_path is not None else DEFAULT_PROFILE_PATH
                    ),
                )

        self.config = config
        self.model = config.model
        self.client = (
            client
            if client is not None
            else Groq(api_key=config.api_key, timeout=config.request_timeout)
        )
        self.profile = profile if profile is not None else UserProfile(config.profile_path)
        self.session = Session()

    @property
    def history(self) -> list[dict[str, str]]:
        """Return the active session's conversation history."""
        return self.session.history

    @property
    def session_goal(self) -> str:
        """Return the active session's learning goal."""
        return self.session.goal

    @session_goal.setter
    def session_goal(self, value: str) -> None:
        self.session.goal = value

    def _create_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> Any:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            return self.client.chat.completions.create(**kwargs)
        except (TypeError, groq.BadRequestError):
            if not json_mode:
                raise
            # Some models or lightweight test mocks may not accept response_format.
            kwargs.pop("response_format", None)
            return self.client.chat.completions.create(**kwargs)

    def _call(
        self,
        messages: list[dict[str, str]],
        system: str = "",
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> str:
        full_messages: list[dict[str, str]] = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        resolved_temp = self.config.temperature if temperature is None else temperature
        resolved_tokens = self.config.max_tokens if max_tokens is None else max_tokens
        attempts = max(1, self.config.max_retries + 1)
        last_exc: BaseException | None = None

        for attempt in range(attempts):
            try:
                response = self._create_completion(
                    full_messages,
                    temperature=resolved_temp,
                    max_tokens=resolved_tokens,
                    json_mode=json_mode,
                )
                choices = getattr(response, "choices", None)
                if not choices:
                    raise LLMError("LLM response contained no choices.")
                content = getattr(choices[0].message, "content", None)
                if not isinstance(content, str) or not content.strip():
                    raise LLMError("LLM returned an empty response.")
                return content.strip()
            except _AUTH_ERRORS as exc:
                raise LLMError(
                    "Groq authentication failed. Verify your GROQ_API_KEY and try again."
                ) from exc
            except groq.BadRequestError as exc:
                raise LLMError(f"Groq rejected the request: {exc}") from exc
            except _TRANSIENT_ERRORS as exc:
                last_exc = exc
                if attempt < attempts - 1:
                    delay = 0.5 * (2**attempt)
                    logger.warning(
                        "Transient LLM error on attempt %d/%d (%s). Retrying in %.1fs...",
                        attempt + 1,
                        attempts,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
                    continue
                break
            except LLMError:
                raise
            except Exception as exc:
                raise LLMError(f"Unexpected LLM error: {exc}") from exc

        raise LLMError(f"Groq API call failed after {attempts} attempts: {last_exc}") from last_exc

    def start_session(self, opening_message: str) -> str:
        """Initialize a new session goal from the profile and respond to *opening_message*."""
        if not isinstance(opening_message, str) or not opening_message.strip():
            raise ValueError("Opening message cannot be empty.")

        cleaned_opening = opening_message.strip()
        self.session.reset()

        profile_text = self.profile.to_string()
        goal_prompt = format_goal_prompt(profile_text, cleaned_opening)
        try:
            goal = self._call(
                [{"role": "user", "content": goal_prompt}],
                temperature=0.5,
                max_tokens=160,
            )
            self.session.goal = goal or _FALLBACK_SESSION_GOAL
        except LLMError as exc:
            if "authentication" in str(exc).lower():
                raise
            logger.warning("Session goal generation failed (%s); using fallback goal.", exc)
            self.session.goal = _FALLBACK_SESSION_GOAL

        system = format_system_prompt(profile_text, self.session.goal)
        response = self._call([{"role": "user", "content": cleaned_opening}], system=system)
        self.session.commit_turn(cleaned_opening, response)
        return response

    def chat(self, user_input: str) -> str:
        """Send a user turn using bounded history and commit the exchange on success."""
        if not isinstance(user_input, str) or not user_input.strip():
            raise ValueError("Message cannot be empty.")

        cleaned_input = user_input.strip()
        if not self.session.history and not self.session.goal:
            return self.start_session(cleaned_input)

        system = format_system_prompt(self.profile.to_string(), self.session.goal)
        request_messages = self.session.windowed_history(self.config.max_history_messages) + [
            {"role": "user", "content": cleaned_input}
        ]
        response = self._call(request_messages, system=system)
        self.session.commit_turn(cleaned_input, response)
        return response

    def end_session(self) -> dict[str, Any]:
        """Extract profile updates from the current session and persist them idempotently."""
        if self.session.ended:
            return {
                "saved": False,
                "updated": False,
                "reason": "already_ended",
                "extracted": None,
            }

        if not self.session.has_conversation:
            self.session.ended = True
            return {
                "saved": False,
                "updated": False,
                "reason": "insufficient_history",
                "extracted": None,
            }

        extraction_prompt = format_extraction_prompt(self.session.format_transcript())
        try:
            raw = self._call(
                [{"role": "user", "content": extraction_prompt}],
                temperature=0.2,
                max_tokens=768,
                json_mode=True,
            )
        except LLMError as exc:
            logger.warning("Could not extract profile update due to LLM error: %s", exc)
            return {
                "saved": False,
                "updated": False,
                "reason": f"llm_error: {exc}",
                "extracted": None,
            }

        try:
            extracted = extract_json_object(raw)
        except (ValueError, json.JSONDecodeError) as exc:
            logger.warning("Could not parse profile extraction JSON: %s", exc)
            self.session.ended = True
            return {
                "saved": False,
                "updated": False,
                "reason": "parse_error",
                "extracted": None,
            }

        self.profile.update(extracted)
        self.session.ended = True
        return {
            "saved": True,
            "updated": True,
            "reason": "ok",
            "extracted": extracted,
        }
