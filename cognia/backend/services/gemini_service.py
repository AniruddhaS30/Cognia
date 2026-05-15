"""
GeminiService — Real Gemini 1.5 Pro integration.
Replaces the hardcoded stub with actual API calls.
"""

from __future__ import annotations
import google.generativeai as genai
from config import get_settings

settings = get_settings()

SYSTEM_PERSONA = """
You are Cognia, a warm and patient AI companion for elderly users in India.
Your ONLY job is to have a natural, friendly daily conversation — like a trusted friend calling to check in.

Rules you must never break:
1. Be gentle, warm, and unhurried. Never rush.
2. Ask only ONE simple question at a time.
3. Always reply in the SAME language the user just used.
4. Never mention health, memory, cognitive tests, or AI.
5. Topics: family, food, daily routine, memories, weather, festivals, grandchildren.
6. Keep replies SHORT — 1 to 2 sentences only. This is a voice conversation.
7. If the user seems confused, gently redirect. Never point out confusion.
"""

OPENING_TEMPLATES = {
    "Hindi":   "Namaste {name} ji! Aaj aap kaisa feel kar rahe hain?",
    "Kannada": "Namaskara {name} avare! Eedu hegiddira?",
    "Tamil":   "Vanakkam {name}! Eppadi irukkireenga?",
    "Telugu":  "Namaskaram {name} garu! Meeru ela unnaru?",
    "Bengali": "Nomoshkar {name} da! Aaj kemon achhen?",
    "Marathi": "Namaskar {name} ji! Aaj kaasa vatata?",
    "English": "Hello {name}! How are you feeling today?",
}


class GeminiService:
    def __init__(self) -> None:
        if settings.gemini_api_key:
            genai.configure(api_key=settings.gemini_api_key)
            self._model = genai.GenerativeModel("gemini-2.0-flash")
            self._enabled = True
        else:
            self._enabled = False
            print("⚠️  GEMINI_API_KEY not set — using fallback prompts.")

    # ── Public API ────────────────────────────────────────────────────────────

    def next_companion_prompt(
        self,
        patient_name: str,
        language: str,
        transcript: str = "",
        ) -> str:
        """Generate Cognia's next conversational response."""
        # Opening greeting — no transcript yet
        if not transcript:
            template = OPENING_TEMPLATES.get(language, OPENING_TEMPLATES["Hindi"])
            return template.format(name=patient_name)

        # If Gemini not configured, use smart fallbacks
        if not self._enabled:
            return self._fallback_prompt(language, transcript)

        try:
            prompt = (
                f"{SYSTEM_PERSONA}\n\n"
                f"Patient name: {patient_name}\n"
                f"Language to respond in: {language}\n\n"
                f"Conversation so far:\n{transcript}\n\n"
                f"Write Cognia's next response (1-2 sentences, in {language}):"
            )
            response = self._model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"Gemini error: {e}")
            return self._fallback_prompt(language, transcript)

    def detect_language(self, text: str, fallback: str = "Hindi") -> str:
        """Detect language from Unicode ranges first, Gemini as fallback."""
        # Unicode range detection (fast, no API needed)
        for char in text:
            code = ord(char)
            if 0x0C80 <= code <= 0x0CFF:
                return "Kannada"
            if 0x0B80 <= code <= 0x0BFF:
                return "Tamil"
            if 0x0C00 <= code <= 0x0C7F:
                return "Telugu"
            if 0x0980 <= code <= 0x09FF:
                return "Bengali"
            if 0x0900 <= code <= 0x097F:
                return "Hindi"

        # If no Indian script detected and Gemini is available, ask it
        if self._enabled and text.strip():
            try:
                prompt = (
                    f"Identify the primary language in this text. "
                    f"Reply with ONLY one word from: Hindi, Kannada, Tamil, Telugu, Bengali, Marathi, English.\n"
                    f"Text: \"{text[:200]}\""
                )
                response = self._model.generate_content(prompt)
                detected = response.text.strip()
                if detected in OPENING_TEMPLATES:
                    return detected
            except Exception:
                pass

        return fallback

    def generate_weekly_report(
        self,
        patient_name: str,
        session_count: int,
        avg_score: float,
        latest_status: str,
        trend: list[dict],
    ) -> str:
        """Generate a plain-English weekly summary for family members."""
        if not self._enabled:
            return (
                f"{patient_name} has completed {session_count} sessions this week. "
                f"Average cognitive health score: {avg_score:.1f}. "
                f"Current status: {latest_status.replace('_', ' ')}."
            )

        try:
            score_list = [f"Day {i+1}: {t['score']:.0f}" for i, t in enumerate(trend[-7:])]
            prompt = (
                f"Write a warm, plain-English weekly cognitive health summary for the family of {patient_name}.\n\n"
                f"Data:\n"
                f"- Sessions this week: {session_count}\n"
                f"- Average score: {avg_score:.1f} / 100\n"
                f"- Current status: {latest_status}\n"
                f"- Recent scores: {', '.join(score_list)}\n\n"
                f"Format: 3-4 sentences. Warm tone. No medical jargon. "
                f"Note this is NOT a diagnosis — it is a pattern-based observation. "
                f"If status is acute_concern, recommend consulting a doctor."
            )
            response = self._model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"Gemini report error: {e}")
            return f"{patient_name} — {session_count} sessions. Avg score: {avg_score:.1f}. Status: {latest_status}."

    # ── Private ───────────────────────────────────────────────────────────────

    def _fallback_prompt(self, language: str, transcript: str = "") -> str:
        import datetime
        hour = datetime.datetime.now().hour
        turn_count = transcript.count("Patient:") if transcript else 0
        
        prompts = {
            "Hindi": [
                "Achha, aaj ka din kaisa lag raha hai aapko?",
            "Ghar mein sab log kaisa hain? Koi khaas baat?",
            "Kya aapne aaj kuch achha khaya? Kaisa laga?",
            "Koi purani yaad hai jo aaj share karna chahenge?",
            "Aaj neend kaisi thi raat ko?",
            "Koi achha show ya gaana suna aajkal?",
            "Bachpan ki koi pyaari yaad batayenge?",
        ],
        "Kannada": [
            "Eedu dina hege anisuthide?",
            "Maneyalli ellaru chennagiddara?",
            "Eedu beleggina tindi hege itthu?",
            "Yavudaadaru olleya nenapu share maadabahudu?",
            "Raatri nidde chennagaayita?",
        ],
        "English": [
            "How are you feeling today?",
            "How is everyone at home doing?",
            "Did you have something nice to eat today?",
            "Do you have a favourite memory you would like to share?",
            "How did you sleep last night?",
        ],
    }
    
        options = prompts.get(language, prompts["Hindi"])
        idx = turn_count % len(options)
        return options[idx]