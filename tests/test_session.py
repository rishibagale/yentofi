"""Tests for Session state, history windowing, and formatting."""

from __future__ import annotations

from core.session import Session


def test_session_commit_and_windowing() -> None:
    session = Session(goal="Explore Bayes theorem")
    for idx in range(5):
        session.commit_turn(f"user-{idx}", f"assistant-{idx}")

    assert session.turn_count == 5
    assert session.has_conversation

    # Odd window size should align to start on a user turn.
    window = session.windowed_history(max_messages=3)
    assert len(window) == 2
    assert window[0] == {"role": "user", "content": "user-4"}
    assert window[1] == {"role": "assistant", "content": "assistant-4"}


def test_session_transcript_and_markdown() -> None:
    session = Session(goal="Sharpen mental models")
    session.commit_turn("What is entropy?", "How would you explain it to a 10-year-old?")

    transcript = session.format_transcript()
    assert "USER: What is entropy?" in transcript
    assert "ASSISTANT: How would you explain it to a 10-year-old?" in transcript

    md = session.to_markdown()
    assert "**Goal:** Sharpen mental models" in md
    assert "**You:** What is entropy?" in md
    assert "**Yentofi:** How would you explain it to a 10-year-old?" in md

    session.reset()
    assert session.history == []
    assert session.goal == ""
    assert not session.ended
