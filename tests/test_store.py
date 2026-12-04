"""Tests for atomic JSON persistence and corruption recovery."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from memory.store import load_json_safe, save_json_atomic


def test_save_and_load_unicode_atomic(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "profile.json"
    payload = {"name": "Àlex 🧠", "interests": ["Quantum ML — basics"]}

    save_json_atomic(target, payload)
    loaded = load_json_safe(target, dict)

    assert loaded == payload
    assert not list(target.parent.glob("*.tmp"))


def test_save_bare_relative_filename_does_not_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    save_json_atomic("bare_profile.json", {"ok": True})
    assert load_json_safe("bare_profile.json", dict) == {"ok": True}


def test_corrupt_json_backs_up_and_recovers_from_bak(tmp_path: Path) -> None:
    target = tmp_path / "user_profile.json"
    save_json_atomic(target, {"session_count": 1, "name": "First"})
    save_json_atomic(target, {"session_count": 2, "name": "Second"})

    # Corrupt primary file; rolling .bak holds the previous valid state ("First").
    target.write_text("{not valid json", encoding="utf-8")

    recovered = load_json_safe(target, lambda: {"session_count": 0})
    assert recovered == {"session_count": 1, "name": "First"}
    corrupt_backups = list(tmp_path.glob("user_profile.corrupt.*.bak"))
    assert len(corrupt_backups) == 1


def test_non_dict_json_falls_back_to_default(tmp_path: Path) -> None:
    target = tmp_path / "bad_root.json"
    target.write_text(json.dumps(["unexpected", "list"]), encoding="utf-8")

    loaded = load_json_safe(target, lambda: {"fallback": True})
    assert loaded == {"fallback": True}
