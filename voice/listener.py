import os
import tempfile

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    import sounddevice as sd
    import soundfile as sf
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False

class VoiceListener:
    def __init__(self, model_size: str = "small"):
        if not WHISPER_AVAILABLE:
            raise RuntimeError("faster-whisper not installed. Run: pip install faster-whisper")
        if not AUDIO_AVAILABLE:
            raise RuntimeError("sounddevice/soundfile not installed. Run: pip install sounddevice soundfile")
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")

    def record(self, duration: int = 10, sample_rate: int = 16000) -> str:
        print(f"[Listening for {duration}s... speak now]")
        audio = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="float32"
        )
        sd.wait()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            sf.write(f.name, audio, sample_rate)
            temp_path = f.name
        return self._transcribe(temp_path)

    def _transcribe(self, audio_path: str) -> str:
        segments, _ = self.model.transcribe(audio_path, beam_size=5)
        text = " ".join([s.text for s in segments]).strip()
        os.unlink(audio_path)
        return text
