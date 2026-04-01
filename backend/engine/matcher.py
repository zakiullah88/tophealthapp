from __future__ import annotations
import logging
import re

logger = logging.getLogger(__name__)

MATCH_THRESHOLD = 0.50  # minimum score to trigger intent match

try:
    from simpful import FuzzySet, FuzzySystem, LinguisticVariable, Triangular_MF
    _FUZZY_AVAILABLE = True
except Exception:  # pragma: no cover
    _FUZZY_AVAILABLE = False
    FuzzySystem = None  # type: ignore[assignment]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def _build_fuzzy_system() -> "FuzzySystem":
    fs = FuzzySystem()

    overlap_lv = LinguisticVariable(
        [FuzzySet(Triangular_MF(0.0,0.0,0.3),"LOW"),
         FuzzySet(Triangular_MF(0.2,0.5,0.8),"MEDIUM"),
         FuzzySet(Triangular_MF(0.6,1.0,1.0),"HIGH")],
        universe_of_discourse=[0.0,1.0]
    )

    length_diff_lv = LinguisticVariable(
        [FuzzySet(Triangular_MF(0.0,0.0,0.3),"SMALL"),
         FuzzySet(Triangular_MF(0.2,0.5,0.8),"MEDIUM"),
         FuzzySet(Triangular_MF(0.6,1.0,1.0),"LARGE")],
        universe_of_discourse=[0.0,1.0]
    )

    score_lv = LinguisticVariable(
        [FuzzySet(Triangular_MF(0.0,0.0,0.4),"LOW"),
         FuzzySet(Triangular_MF(0.3,0.5,0.7),"MEDIUM"),
         FuzzySet(Triangular_MF(0.6,1.0,1.0),"HIGH")],
        universe_of_discourse=[0.0,1.0]
    )

    fs.add_linguistic_variable("overlap", overlap_lv)
    fs.add_linguistic_variable("length_diff", length_diff_lv)
    fs.add_linguistic_variable("score", score_lv)

    fs.add_rules([
        "IF (overlap IS HIGH) AND (length_diff IS SMALL) THEN (score IS HIGH)",
        "IF (overlap IS HIGH) AND (length_diff IS MEDIUM) THEN (score IS HIGH)",
        "IF (overlap IS MEDIUM) AND (length_diff IS SMALL) THEN (score IS MEDIUM)",
        "IF (overlap IS MEDIUM) AND (length_diff IS MEDIUM) THEN (score IS MEDIUM)",
        "IF (overlap IS LOW) OR (length_diff IS LARGE) THEN (score IS LOW)"
    ])

    return fs


_FUZZY_SYSTEM: "FuzzySystem | None" = _build_fuzzy_system() if _FUZZY_AVAILABLE else None


def _score(pattern: str, text: str) -> float:
    p = _normalize(pattern)
    t = _normalize(text)

    if not p or not t:
        return 0.0

    if p in t or t in p:
        return 1.0

    p_words = set(p.split())
    t_words = set(t.split())
    if not p_words:
        return 0.0

    overlap_count = len(p_words & t_words)
    overlap_ratio = overlap_count / len(p_words)

    max_len = max(len(p), len(t))
    length_diff = abs(len(p)-len(t))/max_len if max_len else 0.0

    if not _FUZZY_SYSTEM:
        return max(0.0, min(1.0, overlap_ratio*(1.0-0.3*length_diff)))

    _FUZZY_SYSTEM.set_variable("overlap", overlap_ratio)
    _FUZZY_SYSTEM.set_variable("length_diff", length_diff)
    result = _FUZZY_SYSTEM.inference()
    return float(result.get("score", 0.0))


# ── Public API ──

def match_greeting(text: str, greetings: dict) -> str | None:
    t = _normalize(text)
    categories = [("thanks_patterns","thanks"),("farewell_patterns","farewell"),("patterns","greeting")]
    for key,label in categories:
        for pat in greetings.get(key,[]):
            if _score(_normalize(pat), t) > MATCH_THRESHOLD:
                return label
    return None


def match_service_intent(text: str, services: list[dict], session_slots: dict | None = None) -> tuple[dict, dict] | None:
    """
    Find the best-matching (service, intent) for text using fuzzy logic.
    If session_slots provided, pre-fill any intent slots from user input.
    """
    text_norm = _normalize(text)
    best_score = 0.0
    best_match: tuple[dict, dict] | None = None

    for service in services:
        for intent in service.get("intents", []):
            for pattern in intent.get("patterns", []):
                s = _score(pattern, text_norm)
                if s > best_score:
                    best_score = s
                    best_match = (service, intent)

    if not best_match or best_score < MATCH_THRESHOLD:
        return None

    service, intent = best_match

    # Pre-fill slots if session_slots are provided
    if session_slots is not None and "fields" in intent:
        for field in intent["fields"]:
            slot_name = field["name"]
            if slot_name in session_slots and session_slots[slot_name] is not None:
                # already provided, update intent 'collected' if needed
                field["provided"] = True  # optional flag
            else:
                field["provided"] = False

    logger.debug("Matched intent '%s' (score=%.2f)", intent["name"], best_score)
    return service, intent