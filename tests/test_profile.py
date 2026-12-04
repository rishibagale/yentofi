"""Tests for UserProfile isolation, normalization, and smart merging."""

from __future__ import annotations

from pathlib import Path

import pytest

from memory.profile import DEFAULT_PROFILE, MAX_LIST_ITEMS, UserProfile


def test_default_profile_is_not_shared_across_instances(tmp_path: Path) -> None:
    p1 = UserProfile(tmp_path / "p1.json")
    p2 = UserProfile(tmp_path / "p2.json")

    p1.update({"interests": ["Neuroscience"]})
    assert p2.data["interests"] == []
    assert DEFAULT_PROFILE["interests"] == []


def test_ordered_case_insensitive_dedup_and_malformed_items(tmp_path: Path) -> None:
    profile = UserProfile(tmp_path / "profile.json")
    profile.update(
        {
            "interests": ["Python", "Quantum Computing", {"bad": "dict"}, "", 123],
            "knowledge_gaps": ["Linear Algebra", "Backprop"],
        }
    )
    profile.update(
        {
            "interests": ["python", "Stoic Philosophy", "QUANTUM COMPUTING"],
            "resolved_gaps": ["linear algebra"],
            "knowledge_gaps": ["Gradient Descent"],
        }
    )

    assert profile.data["interests"] == ["Python", "Quantum Computing", "Stoic Philosophy"]
    assert profile.data["knowledge_gaps"] == ["Backprop", "Gradient Descent"]
    assert profile.data["session_count"] == 2


def test_knowledge_domains_monotonic_upgrade_and_case_canonicalization(tmp_path: Path) -> None:
    profile = UserProfile(tmp_path / "profile.json")
    profile.update(
        {
            "knowledge_domains": {
                "Python": "intermediate",
                "Quantum": "BEGINNER",
                "BadTopic": "expert-ish",
            }
        }
    )
    # Attempt downgrade + case variant + upgrade
    profile.update(
        {
            "knowledge_domains": {
                "python": "beginner",
                "quantum": "advanced",
            }
        }
    )

    assert profile.data["knowledge_domains"] == {
        "Python": "intermediate",
        "Quantum": "advanced",
    }


def test_ignores_llm_session_count_and_last_updated_injection(tmp_path: Path) -> None:
    profile = UserProfile(tmp_path / "profile.json")
    profile.update(
        {
            "session_count": 999,
            "last_updated": "1999-01-01",
            "unknown_field": "malicious",
            "thinking_patterns": ["first-principles"],
        }
    )

    assert profile.data["session_count"] == 1
    assert profile.data["last_updated"] != "1999-01-01"
    assert "unknown_field" not in profile.data
    assert "Thinking patterns: first-principles" in profile.to_string()


def test_list_items_are_capped_keeping_most_recent(tmp_path: Path) -> None:
    profile = UserProfile(tmp_path / "profile.json")
    items = [f"topic-{i}" for i in range(MAX_LIST_ITEMS + 5)]
    profile.update({"interests": items})

    assert len(profile.data["interests"]) == MAX_LIST_ITEMS
    assert profile.data["interests"][0] == "topic-5"
    assert profile.data["interests"][-1] == f"topic-{MAX_LIST_ITEMS + 4}"


def test_reset_restores_fresh_profile_text(tmp_path: Path) -> None:
    profile = UserProfile(tmp_path / "profile.json")
    assert profile.to_string().startswith("New user")

    profile.update({"name": "Rishi", "interests": ["AI"]})
    assert "Name: Rishi" in profile.to_string()

    profile.reset()
    assert profile.data["session_count"] == 0
    assert profile.to_string().startswith("New user")


def test_update_rejects_non_dict(tmp_path: Path) -> None:
    profile = UserProfile(tmp_path / "profile.json")
    with pytest.raises(TypeError):
        profile.update(["not", "a", "dict"])  # type: ignore[arg-type]
