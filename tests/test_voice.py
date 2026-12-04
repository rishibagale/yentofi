"""Tests for VoiceListener temp file safety and error handling."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from voice import listener as listener_mod
from voice.listener import VoiceInputError, VoiceListener


@dataclass
class FakeSegment:
    text: str


class FakeWhisperModel:
    def __init__(self, segments: list[FakeSegment] | Exception) -> None:
        self.segments = segments
        self.seen_paths: list[str] = []

    def transcribe(self, audio_path: str, beam_size: int = 5):
        self.seen_paths.append(audio_path)
        if isinstance(self.segments, Exception):
            raise self.segments
        return self.segments, None


def test_missing_dependencies_raise_voice_input_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(listener_mod, "WHISPER_AVAILABLE", False)
    with pytest.raises(VoiceInputError, match="faster-whisper"):
        VoiceListener()

    monkeypatch.setattr(listener_mod, "WHISPER_AVAILABLE", True)
    monkeypatch.setattr(listener_mod, "WhisperModel", object())
    monkeypatch.setattr(listener_mod, "AUDIO_AVAILABLE", False)
    monkeypatch.setattr(listener_mod, "AUDIO_IMPORT_ERROR", "PortAudio library not found")
    with pytest.raises(VoiceInputError, match="PortAudio library not found"):
        VoiceListener()


def test_import_survives_portaudio_oserror(monkeypatch: pytest.MonkeyPatch) -> None:
    import builtins
    import importlib.util

    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "sounddevice":
            raise OSError("PortAudio library not found")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    spec = importlib.util.spec_from_file_location(
        "_test_voice_listener_isolated",
        listener_mod.__file__,
    )
    assert spec is not None and spec.loader is not None
    isolated = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(isolated)

    assert not isolated.AUDIO_AVAILABLE
    assert "PortAudio library not found" in isolated.AUDIO_IMPORT_ERROR


def test_record_validates_parameters() -> None:
    voice = VoiceListener(model=FakeWhisperModel([]))
    with pytest.raises(ValueError, match="duration"):
        voice.record(duration=0)
    with pytest.raises(ValueError, match="sample_rate"):
        voice.record(sample_rate=-1)
    with pytest.raises(ValueError, match="channels"):
        voice.record(channels=0)


def test_record_cleans_up_temp_file_even_on_transcription_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_sd = SimpleNamespace(rec=lambda *a, **kw: [0.0, 0.1], wait=lambda: None)
    fake_sf = SimpleNamespace(write=lambda path, data, sr: Path(path).write_bytes(b"RIFF"))
    monkeypatch.setattr(listener_mod, "AUDIO_AVAILABLE", True)
    monkeypatch.setattr(listener_mod, "sd", fake_sd)
    monkeypatch.setattr(listener_mod, "sf", fake_sf)

    model = FakeWhisperModel(RuntimeError("decode crash"))
    voice = VoiceListener(model=model)

    with pytest.raises(VoiceInputError, match="Audio transcription failed"):
        voice.record(duration=1)

    assert len(model.seen_paths) == 1
    assert not Path(model.seen_paths[0]).exists()


def test_record_success_and_cleanup(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_sd = SimpleNamespace(rec=lambda *a, **kw: [0.0, 0.1], wait=lambda: None)
    fake_sf = SimpleNamespace(write=lambda path, data, sr: Path(path).write_bytes(b"RIFF"))
    monkeypatch.setattr(listener_mod, "AUDIO_AVAILABLE", True)
    monkeypatch.setattr(listener_mod, "sd", fake_sd)
    monkeypatch.setattr(listener_mod, "sf", fake_sf)

    model = FakeWhisperModel([FakeSegment("Hello"), FakeSegment(" Yentofi ")])
    voice = VoiceListener(model=model)
    text = voice.record(duration=1)

    assert text == "Hello Yentofi"
    assert not Path(model.seen_paths[0]).exists()


def test_device_error_maps_to_voice_input_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_rec(*args, **kwargs):
        raise OSError("No default input device")

    fake_sd = SimpleNamespace(rec=fail_rec, wait=lambda: None)
    fake_sf = SimpleNamespace(write=lambda *a, **kw: None)
    monkeypatch.setattr(listener_mod, "AUDIO_AVAILABLE", True)
    monkeypatch.setattr(listener_mod, "sd", fake_sd)
    monkeypatch.setattr(listener_mod, "sf", fake_sf)

    voice = VoiceListener(model=FakeWhisperModel([]))
    with pytest.raises(VoiceInputError, match="Microphone recording failed"):
        voice.record(duration=1)
