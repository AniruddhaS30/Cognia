from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class MarkerResult:
    marker_key: str
    marker_name: str
    score: float
    evidence: str


MARKER_NAMES = {
    "within_session_repetition": "Repetition (within session)",
    "cross_session_repetition": "Repetition (cross session)",
    "response_latency": "Response Latency",
    "vocabulary_richness": "Vocabulary Richness",
    "semantic_coherence": "Semantic Coherence",
    "temporal_orientation": "Temporal Orientation",
    "tangential_drift": "Tangential Drift",
    "self_correction_rate": "Self-Correction Rate",
    "proper_noun_recall": "Proper Noun Recall",
    "sentence_complexity": "Sentence Complexity",
    "emotional_flatness": "Emotional Flatness",
}

SELF_CORRECTIONS = ("i mean", "actually", "wait", "matlab", "nahi", "sorry")
TEMPORAL_CONFUSION = ("kal", "parso", "yaad nahi", "don't remember", "not sure", "which day")
LOW_AFFECT = ("theek", "fine", "nothing", "same", "okay")


def analyze_markers(
    transcript: str,
    previous_transcripts: list[str] | None = None,
    response_latency_ms: int | None = None,
) -> list[MarkerResult]:
    previous_transcripts = previous_transcripts or []
    words = _words(transcript)
    sentences = _sentences(transcript)

    results = [
        _within_session_repetition(words),
        _cross_session_repetition(transcript, previous_transcripts),
        _response_latency(response_latency_ms),
        _vocabulary_richness(words),
        _semantic_coherence(transcript),
        _temporal_orientation(transcript),
        _tangential_drift(sentences),
        _self_correction_rate(transcript),
        _proper_noun_recall(transcript),
        _sentence_complexity(words, sentences),
        _emotional_flatness(transcript),
    ]
    return results


def _words(text: str) -> list[str]:
    return re.findall(r"[\w']+", text.lower())


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"[.!?।]+", text) if part.strip()]


def _result(key: str, score: float, evidence: str) -> MarkerResult:
    return MarkerResult(key, MARKER_NAMES[key], max(0, min(100, round(score, 2))), evidence)


def _within_session_repetition(words: list[str]) -> MarkerResult:
    if not words:
        return _result("within_session_repetition", 100, "No transcript yet.")
    repeated = len(words) - len(set(words))
    ratio = repeated / max(len(words), 1)
    score = 100 - ratio * 140
    return _result("within_session_repetition", score, f"{repeated} repeated tokens in this session.")


def _cross_session_repetition(transcript: str, previous_transcripts: list[str]) -> MarkerResult:
    current = set(_words(transcript))
    best_overlap = 0.0
    for previous in previous_transcripts:
        other = set(_words(previous))
        if current and other:
            best_overlap = max(best_overlap, len(current & other) / len(current | other))
    score = 100 - best_overlap * 120
    return _result("cross_session_repetition", score, f"Best historical lexical overlap: {best_overlap:.2f}.")


def _response_latency(response_latency_ms: int | None) -> MarkerResult:
    if response_latency_ms is None:
        return _result("response_latency", 100, "No latency metadata supplied.")
    score = 100 if response_latency_ms <= 2500 else 100 - ((response_latency_ms - 2500) / 100)
    return _result("response_latency", score, f"Response latency: {response_latency_ms} ms.")


def _vocabulary_richness(words: list[str]) -> MarkerResult:
    if not words:
        return _result("vocabulary_richness", 100, "No transcript yet.")
    ttr = len(set(words)) / len(words)
    score = 45 + ttr * 65
    return _result("vocabulary_richness", score, f"Type-token ratio: {ttr:.2f}.")


def _semantic_coherence(transcript: str) -> MarkerResult:
    filler_count = len(re.findall(r"\b(kya|what|thing|baat|stuff)\b", transcript.lower()))
    score = 100 - filler_count * 8
    return _result("semantic_coherence", score, f"Found {filler_count} vague/filler terms.")


def _temporal_orientation(transcript: str) -> MarkerResult:
    lower = transcript.lower()
    hits = [phrase for phrase in TEMPORAL_CONFUSION if phrase in lower]
    score = 100 - len(hits) * 18
    return _result("temporal_orientation", score, f"Temporal confusion cues: {', '.join(hits) or 'none'}.")


def _tangential_drift(sentences: list[str]) -> MarkerResult:
    if len(sentences) < 2:
        return _result("tangential_drift", 100, "Not enough sentence transitions to assess drift.")
    token_sets = [set(_words(sentence)) for sentence in sentences]
    overlaps = []
    for index in range(1, len(token_sets)):
        union = token_sets[index - 1] | token_sets[index]
        overlaps.append(len(token_sets[index - 1] & token_sets[index]) / max(len(union), 1))
    avg_overlap = sum(overlaps) / len(overlaps)
    score = 70 + avg_overlap * 30
    return _result("tangential_drift", score, f"Average sentence-to-sentence overlap: {avg_overlap:.2f}.")


def _self_correction_rate(transcript: str) -> MarkerResult:
    lower = transcript.lower()
    hits = [phrase for phrase in SELF_CORRECTIONS if phrase in lower]
    score = 100 - len(hits) * 12
    return _result("self_correction_rate", score, f"Self-correction cues: {', '.join(hits) or 'none'}.")


def _proper_noun_recall(transcript: str) -> MarkerResult:
    lower = transcript.lower()
    confusion = len(re.findall(r"\b(beti|beta|name|naam|place|jagah)\b.*\b(matlab|actually|nahi|wait)\b", lower))
    score = 100 - confusion * 25
    return _result("proper_noun_recall", score, f"Name/place confusion patterns: {confusion}.")


def _sentence_complexity(words: list[str], sentences: list[str]) -> MarkerResult:
    if not sentences:
        return _result("sentence_complexity", 100, "No complete sentence yet.")
    avg_len = len(words) / len(sentences)
    score = min(100, 55 + avg_len * 4)
    return _result("sentence_complexity", score, f"Average sentence length: {avg_len:.1f} words.")


def _emotional_flatness(transcript: str) -> MarkerResult:
    lower = transcript.lower()
    low_affect_hits = sum(1 for phrase in LOW_AFFECT if phrase in lower)
    expressive_hits = len(re.findall(r"\b(happy|khush|achha|great|excited|nice|pyaar)\b", lower))
    score = 88 - low_affect_hits * 8 + expressive_hits * 4
    return _result("emotional_flatness", score, f"Low-affect cues: {low_affect_hits}; expressive cues: {expressive_hits}.")
