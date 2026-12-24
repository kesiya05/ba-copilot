"""Speech to text with Whisper (runs on your own computer)."""
from functools import lru_cache


@lru_cache(maxsize=1)
def _model(size: str):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Audio needs: pip install -r requirements-audio.txt") from exc
    return WhisperModel(size, device="cpu", compute_type="int8")


def transcribe(path: str, size: str = "base") -> str:
    segments, _ = _model(size).transcribe(path)
    return "\n".join(s.text.strip() for s in segments)
