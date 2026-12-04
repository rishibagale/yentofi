"""Tests for CLI entrypoints, knowledge stub, and UI syntax sanity."""

from __future__ import annotations

import py_compile
from pathlib import Path

import pytest

import main as cli_main
from core.config import API_KEY_PLACEHOLDER
from knowledge.retriever import KnowledgeRetriever
from memory.profile import UserProfile


def test_cli_show_profile(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    profile_path = tmp_path / "profile.json"
    profile = UserProfile(profile_path)
    profile.update({"interests": ["Category Theory"]})

    exit_code = cli_main.main(["--show-profile", "--profile", str(profile_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Category Theory" in captured.out


def test_cli_rejects_placeholder_api_key(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli_main, "load_dotenv", lambda: False)
    monkeypatch.setenv("GROQ_API_KEY", API_KEY_PLACEHOLDER)

    exit_code = cli_main.main([])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "GROQ_API_KEY" in captured.err


def test_cli_rejects_non_positive_duration() -> None:
    assert cli_main.main(["--duration", "0"]) == 2


def test_knowledge_retriever_stub_contract() -> None:
    retriever = KnowledgeRetriever()
    assert not retriever.is_ready()
    assert retriever.retrieve("synaptic plasticity") == []
    assert retriever.retrieve("   ") == []
    assert retriever.retrieve("physics", top_k=0) == []


def test_app_py_compiles_cleanly() -> None:
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    py_compile.compile(str(app_path), doraise=True)
