"""Local CPU voice capture and transcription via sounddevice and faster-whisper."""

from __future__ import annotations

import contextlib
import os
import tempfile
from typing import Any

try:
    from faster_whisper import WhisperModel

    WHISPER_AVAILABLE = True
    WHISPER_IMPORT_ERROR = ""
except (ImportError, OSError) as exc:
    WhisperModel = None  # type: ignore[assignment]
    WHISPER_AVAILABLE = False
    WHISPER_IMPORT_ERROR = str(exc)

try:
    import sounddevice as sd
    import soundfile as sf

    AUDIO_AVAILABLE = True
    AUDIO_IMPORT_ERROR = ""
except (ImportError, OSError) as exc:
    sd = None  # type: ignore[assignment]
    sf = None  # type: ignore[assignment]
    AUDIO_AVAILABLE = False
    AUDIO_IMPORT_ERROR = str(exc)


class VoiceInputError(RuntimeError):
    """Raised when audio capture dependencies, hardware, or transcription fail."""


def _ensure_audio_available() -> None:
    if not AUDIO_AVAILABLE or sd is None or sf is None:
        detail = f" ({AUDIO_IMPORT_ERROR})" if AUDIO_IMPORT_ERROR else ""
        raise VoiceInputError(
            f"sounddevice/soundfile are unavailable{detail}. "
            "Run: pip install sounddevice soundfile "
            "(and install PortAudio / libportaudio2 on Linux)."
        )


class VoiceListener:
    """Records microphone audio and transcribes it locally with faster-whisper."""

    def __init__(self, model_size: str = "small", *, model: Any | None = None) -> None:
        if not isinstance(model_size, str) or not model_size.strip():
            raise ValueError("model_size must be a non-empty Whisper model identifier.")

        if model is not None:
            self.model = model
            return

        if not WHISPER_AVAILABLE or WhisperModel is None:
            detail = f" ({WHISPER_IMPORT_ERROR})" if WHISPER_IMPORT_ERROR else ""
            raise VoiceInputError(
                f"faster-whisper is unavailable{detail}. Run: pip install faster-whisper"
            )
        _ensure_audio_available()

        try:
            self.model = WhisperModel(model_size.strip(), device="cpu", compute_type="int8")
        except Exception as exc:
            raise VoiceInputError(
                f"Failed to load Whisper model '{model_size.strip()}': {exc}"
            ) from exc

    def record(
        self,
        duration: int | float = 8,
        sample_rate: int = 16000,
        channels: int = 1,
    ) -> str:
        """Record audio from the default microphone and return the transcribed text."""
        if duration <= 0:
            raise ValueError("duration must be positive.")
        if sample_rate <= 0:
            raise ValueError("sample_rate must be positive.")
        if channels < 1:
            raise ValueError("channels must be at least 1.")

        _ensure_audio_available()

        print(f"[Listening for {duration}s... speak now]")
        try:
            audio = sd.rec(
                int(duration * sample_rate),
                samplerate=sample_rate,
                channels=channels,
                dtype="float32",
            )
            sd.wait()
        except Exception as exc:
            raise VoiceInputError(
                "Microphone recording failed. Check that a microphone is connected, "
                f"permitted, and PortAudio is available ({exc})."
            ) from exc

        fd, temp_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            sf.write(temp_path, audio, sample_rate)
            return self._transcribe(temp_path)
        except VoiceInputError:
            raise
        except Exception as exc:
            raise VoiceInputError(f"Failed to process recorded audio: {exc}") from exc
        finally:
            if os.path.exists(temp_path):
                with contextlib.suppress(OSError):
                    os.unlink(temp_path)

    def _transcribe(self, audio_path: str) -> str:
        """Transcribe a WAV file at *audio_path* using the loaded Whisper model."""
        try:
            segments, _ = self.model.transcribe(audio_path, beam_size=5)
            return " ".join(s.text.strip() for s in segments if getattr(s, "text", "").strip())
        except Exception as exc:
            raise VoiceInputError(f"Audio transcription failed: {exc}") from exc
