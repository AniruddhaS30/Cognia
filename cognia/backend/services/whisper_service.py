"""
WhisperService — Real Whisper STT integration.
Replaces the NotImplementedError stub.
Handles: audio file → transcript + word-level timestamps.
Word timestamps are used by marker_service for Response Latency scoring.
"""

from __future__ import annotations
import os
import tempfile
from dataclasses import dataclass, field

# Whisper is loaded lazily so the backend starts fast
_whisper_model = None


def _get_model():
    global _whisper_model
    if _whisper_model is None:
        import whisper
        print("⏳ Loading Whisper model (first run only)...")
        # "base" = best speed/accuracy balance for Indian languages
        # Switch to "small" for better Hindi/multilingual accuracy if you have RAM
        _whisper_model = whisper.load_model("base")
        print("✅ Whisper model loaded.")
    return _whisper_model


LANGUAGE_CODES = {
    "Hindi":   "hi",
    "Kannada": "kn",
    "Tamil":   "ta",
    "Telugu":  "te",
    "Bengali": "bn",
    "Marathi": "mr",
    "English": "en",
}


@dataclass(frozen=True)
class Transcription:
    text: str
    word_timestamps: list[dict] = field(default_factory=list)
    detected_language: str = "unknown"
    duration_seconds: float = 0.0
    response_latency_ms: int | None = None  # pause before first word in ms


class WhisperService:

    def transcribe_audio(self, audio_path: str, language: str | None = None) -> Transcription:
        """
        Transcribe an audio file.
        Returns full transcript + word-level timestamps for latency scoring.

        audio_path: path to audio file (.webm, .aac, .mp3, .wav, .m4a all work)
        language:   hint to Whisper (e.g. "Hindi") — improves accuracy for Indian languages
        """
        model = _get_model()

        options: dict = {"word_timestamps": True, "verbose": False}
        if language:
            code = LANGUAGE_CODES.get(language)
            if code:
                options["language"] = code

        result = model.transcribe(audio_path, **options)

        # Extract word timestamps from segments
        words = []
        for segment in result.get("segments", []):
            for w in segment.get("words", []):
                words.append({
                    "word":  w.get("word", "").strip(),
                    "start": round(w.get("start", 0.0), 3),
                    "end":   round(w.get("end",   0.0), 3),
                })

        # Duration = end of last segment
        segments = result.get("segments", [])
        duration = round(segments[-1]["end"], 2) if segments else 0.0

        # Response latency = gap before first word (silence at start)
        latency_ms = None
        if words:
            latency_ms = int(words[0]["start"] * 1000)

        return Transcription(
            text=result.get("text", "").strip(),
            word_timestamps=words,
            detected_language=result.get("language", "unknown"),
            duration_seconds=duration,
            response_latency_ms=latency_ms,
        )

    def transcribe_bytes(self, audio_bytes: bytes, suffix: str = ".webm", language: str | None = None) -> Transcription:
        """
        Convenience method: accepts raw audio bytes (e.g. from Flutter upload).
        Saves to a temp file, transcribes, cleans up.
        """
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        try:
            tmp.write(audio_bytes)
            tmp.close()
            return self.transcribe_audio(tmp.name, language=language)
        finally:
            try:
                os.remove(tmp.name)
            except Exception:
                pass

    def calculate_latency_ms(self, word_timestamps: list[dict]) -> int:
        """
        Calculate meaningful pause durations within a response.
        Used by marker_service for Response Latency scoring.
        Returns average inter-word pause in ms (pauses > 500ms only).
        """
        if len(word_timestamps) < 2:
            return 0

        long_pauses = []
        for i in range(1, len(word_timestamps)):
            gap_ms = int((word_timestamps[i]["start"] - word_timestamps[i-1]["end"]) * 1000)
            if gap_ms > 500:  # Only meaningful pauses
                long_pauses.append(gap_ms)

        return int(sum(long_pauses) / len(long_pauses)) if long_pauses else 0
