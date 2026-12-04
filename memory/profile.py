"""User profile model, normalization, and cross-session merging."""

from __future__ import annotations

import copy
from datetime import datetime
from pathlib import Path
from typing import Any

from memory.store import load_json_safe, save_json_atomic

DEFAULT_PROFILE_PATH = "memory/user_profile.json"
MAX_LIST_ITEMS = 25

DOMAIN_LEVELS: dict[str, int] = {
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
}

DEFAULT_PROFILE: dict[str, Any] = {
    "name": "",
    "interests": [],
    "knowledge_domains": {},
    "thinking_patterns": [],
    "current_goals": [],
    "knowledge_gaps": [],
    "learning_style": "",
    "session_count": 0,
    "last_updated": "",
}

_LIST_FIELDS = ("interests", "thinking_patterns", "current_goals", "knowledge_gaps")
_STRING_FIELDS = ("name", "learning_style")


def _default_profile() -> dict[str, Any]:
    """Return an isolated deep copy of ``DEFAULT_PROFILE``."""
    return copy.deepcopy(DEFAULT_PROFILE)


def _merge_string_list(
    existing: list[str],
    incoming: Any,
    max_items: int = MAX_LIST_ITEMS,
) -> list[str]:
    """Merge string items preserving insertion order and case-insensitive uniqueness."""
    merged: list[str] = []
    seen: set[str] = set()

    for source in (existing, incoming if isinstance(incoming, list) else []):
        for item in source:
            if not isinstance(item, str):
                continue
            cleaned = item.strip()
            if not cleaned:
                continue
            key = cleaned.lower()
            if key not in seen:
                seen.add(key)
                merged.append(cleaned)

    if len(merged) > max_items:
        return merged[-max_items:]
    return merged


def _normalize_domains(raw_domains: Any) -> dict[str, str]:
    """Validate and normalize domain-to-level mappings."""
    if not isinstance(raw_domains, dict):
        return {}

    normalized: dict[str, str] = {}
    key_map: dict[str, str] = {}

    for domain, level in raw_domains.items():
        if not isinstance(domain, str) or not isinstance(level, str):
            continue
        clean_domain = domain.strip()
        clean_level = level.strip().lower()
        if not clean_domain or clean_level not in DOMAIN_LEVELS:
            continue

        lookup = clean_domain.lower()
        canonical = key_map.get(lookup, clean_domain)
        key_map[lookup] = canonical
        normalized[canonical] = clean_level

    return normalized


def _normalize_profile(raw: dict[str, Any]) -> dict[str, Any]:
    """Coerce an arbitrary loaded dictionary into the canonical profile schema."""
    profile = _default_profile()

    for field in _STRING_FIELDS:
        value = raw.get(field)
        if isinstance(value, str):
            profile[field] = value.strip()

    for field in _LIST_FIELDS:
        profile[field] = _merge_string_list([], raw.get(field, []))

    profile["knowledge_domains"] = _normalize_domains(raw.get("knowledge_domains", {}))

    raw_count = raw.get("session_count", 0)
    if isinstance(raw_count, int) and not isinstance(raw_count, bool) and raw_count >= 0:
        profile["session_count"] = raw_count

    last_updated = raw.get("last_updated", "")
    if isinstance(last_updated, str):
        profile["last_updated"] = last_updated

    return profile


class UserProfile:
    """Manages persistent user knowledge, goals, and thinking patterns across sessions."""

    def __init__(self, profile_path: str | Path = DEFAULT_PROFILE_PATH):
        self.profile_path = Path(profile_path)
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        raw = load_json_safe(self.profile_path, _default_profile)
        return _normalize_profile(raw)

    def save(self) -> Path:
        """Persist the current profile atomically and update ``last_updated``."""
        self.data["last_updated"] = datetime.now().isoformat()
        return save_json_atomic(self.profile_path, self.data)

    def update(self, extracted: dict[str, Any]) -> dict[str, Any]:
        """Merge extracted session insights into the profile and persist to disk.

        - List fields merge in insertion order with case-insensitive deduplication.
        - ``knowledge_domains`` match case-insensitively and only upgrade mastery level.
        - Optional ``resolved_gaps`` remove mastered items from ``knowledge_gaps``.
        - ``session_count`` and ``last_updated`` remain strictly system-managed.
        """
        if not isinstance(extracted, dict):
            raise TypeError(f"Expected dict for profile update, got {type(extracted).__name__}")

        for field in _LIST_FIELDS:
            if field in extracted:
                self.data[field] = _merge_string_list(self.data[field], extracted[field])

        resolved = extracted.get("resolved_gaps")
        if isinstance(resolved, list):
            resolved_keys = {
                item.strip().lower() for item in resolved if isinstance(item, str) and item.strip()
            }
            if resolved_keys:
                self.data["knowledge_gaps"] = [
                    gap for gap in self.data["knowledge_gaps"] if gap.lower() not in resolved_keys
                ]

        incoming_domains = _normalize_domains(extracted.get("knowledge_domains"))
        if incoming_domains:
            canonical_map = {k.lower(): k for k in self.data["knowledge_domains"]}
            for domain, new_level in incoming_domains.items():
                lookup = domain.lower()
                if lookup in canonical_map:
                    existing_key = canonical_map[lookup]
                    current_level = self.data["knowledge_domains"][existing_key]
                    if DOMAIN_LEVELS[new_level] >= DOMAIN_LEVELS.get(current_level, 0):
                        self.data["knowledge_domains"][existing_key] = new_level
                else:
                    canonical_map[lookup] = domain
                    self.data["knowledge_domains"][domain] = new_level

        for field in _STRING_FIELDS:
            value = extracted.get(field)
            if isinstance(value, str) and value.strip():
                self.data[field] = value.strip()

        self.data["session_count"] += 1
        self.save()
        return copy.deepcopy(self.data)

    def reset(self) -> dict[str, Any]:
        """Reset the profile to defaults and save atomically."""
        self.data = _default_profile()
        self.save()
        return copy.deepcopy(self.data)

    def summary(self) -> dict[str, Any]:
        """Return a deep copy of the structured profile data."""
        return copy.deepcopy(self.data)

    def to_string(self) -> str:
        """Render the profile as a compact prompt-friendly string."""
        has_data = any(
            [
                self.data["name"],
                self.data["interests"],
                self.data["knowledge_domains"],
                self.data["thinking_patterns"],
                self.data["current_goals"],
                self.data["knowledge_gaps"],
                self.data["learning_style"],
                self.data["session_count"] > 0,
            ]
        )
        if not has_data:
            return "New user — no profile yet. Start fresh."

        lines: list[str] = []
        if self.data["name"]:
            lines.append(f"Name: {self.data['name']}")
        if self.data["interests"]:
            lines.append(f"Interests: {', '.join(self.data['interests'])}")
        if self.data["knowledge_domains"]:
            domains = ", ".join(
                f"{k} ({v})" for k, v in self.data["knowledge_domains"].items()
            )
            lines.append(f"Knowledge: {domains}")
        if self.data["thinking_patterns"]:
            lines.append(f"Thinking patterns: {', '.join(self.data['thinking_patterns'])}")
        if self.data["current_goals"]:
            lines.append(f"Goals: {', '.join(self.data['current_goals'])}")
        if self.data["knowledge_gaps"]:
            lines.append(f"Gaps to explore: {', '.join(self.data['knowledge_gaps'])}")
        if self.data["learning_style"]:
            lines.append(f"Learning style: {self.data['learning_style']}")
        lines.append(f"Sessions completed: {self.data['session_count']}")
        return "\n".join(lines)
