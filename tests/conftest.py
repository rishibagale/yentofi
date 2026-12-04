"""Shared offline test doubles for Yentofi's unit and integration tests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class FakeMessage:
    content: str | None


@dataclass
class FakeChoice:
    message: FakeMessage


@dataclass
class FakeResponse:
    choices: list[FakeChoice]


class FakeChatCompletions:
    """Scriptable fake matching ``groq.Groq().chat.completions``."""

    def __init__(self, outcomes: list[Any]) -> None:
        self._outcomes = list(outcomes)
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if not self._outcomes:
            raise AssertionError("Unexpected Groq API call in test.")
        next_item = self._outcomes.pop(0)
        if isinstance(next_item, BaseException):
            raise next_item
        if callable(next_item):
            return next_item(kwargs)
        return FakeResponse(choices=[FakeChoice(message=FakeMessage(content=next_item))])


class FakeChat:
    def __init__(self, completions: FakeChatCompletions) -> None:
        self.completions = completions


class FakeGroqClient:
    """Minimal drop-in fake for ``groq.Groq``."""

    def __init__(self, outcomes: list[Any]) -> None:
        self.completions = FakeChatCompletions(outcomes)
        self.chat = FakeChat(self.completions)
