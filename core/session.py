"""Session state, bounded context windowing, and transcript formatting."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4


@dataclass
class Session:
    """Tracks conversation state for a single Yentofi thinking session."""

    session_id: str = field(default_factory=lambda: uuid4().hex[:12])
    started_at: datetime = field(default_factory=datetime.now)
    goal: str = ""
    history: list[dict[str, str]] = field(default_factory=list)
    ended: bool = False

    @property
    def turn_count(self) -> int:
        """Return the number of completed user-assistant exchanges."""
        return len(self.history) // 2

    @property
    def has_conversation(self) -> bool:
        """Return True when at least one complete user-assistant turn exists."""
        return len(self.history) >= 2

    def commit_turn(self, user_message: str, assistant_message: str) -> None:
        """Append a completed user/assistant pair atomically."""
        self.history.append({"role": "user", "content": user_message})
        self.history.append({"role": "assistant", "content": assistant_message})

    def windowed_history(self, max_messages: int | None = None) -> list[dict[str, str]]:
        """Return recent messages up to *max_messages*, aligned to start on a user turn."""
        if max_messages is None or max_messages <= 0 or len(self.history) <= max_messages:
            return [dict(item) for item in self.history]

        sliced = self.history[-max_messages:]
        if sliced and sliced[0].get("role") == "assistant":
            sliced = sliced[1:]
        return [dict(item) for item in sliced]

    def format_transcript(self) -> str:
        """Format conversation history as plain text for profile extraction."""
        return "\n".join(
            f"{message['role'].upper()}: {message['content']}" for message in self.history
        )

    def to_markdown(self) -> str:
        """Render the session transcript and goal as Markdown."""
        lines = [
            f"# Yentofi Session ({self.started_at.strftime('%Y-%m-%d %H:%M')})",
            "",
            f"- **Session ID:** `{self.session_id}`",
            f"- **Goal:** {self.goal or 'Not set'}",
            f"- **Turns:** {self.turn_count}",
            "",
            "---",
            "",
        ]
        for message in self.history:
            speaker = "You" if message["role"] == "user" else "Yentofi"
            lines.append(f"**{speaker}:** {message['content']}")
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"

    def reset(self) -> None:
        """Clear conversation state for a brand-new session."""
        self.session_id = uuid4().hex[:12]
        self.started_at = datetime.now()
        self.goal = ""
        self.history.clear()
        self.ended = False
