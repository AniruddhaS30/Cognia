MARKER_WEIGHTS = {
    "within_session_repetition": 0.12,
    "cross_session_repetition": 0.10,
    "response_latency": 0.09,
    "vocabulary_richness": 0.09,
    "semantic_coherence": 0.10,
    "temporal_orientation": 0.10,
    "tangential_drift": 0.08,
    "self_correction_rate": 0.08,
    "proper_noun_recall": 0.08,
    "sentence_complexity": 0.08,
    "emotional_flatness": 0.08,
}


def overall_score(marker_scores: dict[str, float]) -> float:
    total = 0.0
    for marker_key, weight in MARKER_WEIGHTS.items():
        total += marker_scores.get(marker_key, 100.0) * weight
    return round(total, 2)


def status_for_score(score: float) -> str:
    if score >= 80:
        return "healthy"
    if score >= 60:
        return "mild_concern"
    if score >= 40:
        return "moderate_concern"
    return "acute_concern"
