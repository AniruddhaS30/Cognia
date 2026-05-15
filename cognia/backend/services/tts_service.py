"""
TTSService — Google Text-to-Speech (gTTS).
Converts Cognia's text responses to audio.
Returns base64-encoded MP3 so Flutter can play it directly.
"""

from __future__ import annotations
import base64
import os
import tempfile

from gtts import gTTS

LANGUAGE_CODES = {
    "Hindi":   "hi",
    "Kannada": "kn",
    "Tamil":   "ta",
    "Telugu":  "te",
    "Bengali": "bn",
    "Marathi": "mr",
    "English": "en",
}


class TTSService:

    def speak(self, text: str, language: str = "Hindi") -> str:
        """
        Convert text to speech.
        Returns base64-encoded MP3 string — ready to send to Flutter.
        Flutter decodes it and plays via audioplayers package.
        """
        lang_code = LANGUAGE_CODES.get(language, "hi")
        tts = gTTS(text=text, lang=lang_code, slow=False)

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        try:
            tts.save(tmp.name)
            tmp.close()
            with open(tmp.name, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
        finally:
            try:
                os.remove(tmp.name)
            except Exception:
                pass

    def speak_to_file(self, text: str, language: str = "Hindi", output_path: str | None = None) -> str:
        """
        Save TTS audio to a file. Returns the file path.
        Useful for testing or pre-generating demo audio.
        """
        lang_code = LANGUAGE_CODES.get(language, "hi")
        tts = gTTS(text=text, lang=lang_code, slow=False)

        if not output_path:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            output_path = tmp.name
            tmp.close()

        tts.save(output_path)
        return output_path
