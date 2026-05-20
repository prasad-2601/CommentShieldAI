"""
CommentShield AI — Toxicity Model Wrapper
Uses: unitary/toxic-bert via HuggingFace transformers
Compatible with transformers >= 4.40
"""

import threading
from transformers import pipeline

_model = None
_lock = threading.Lock()

LABEL_MAP = {
    "toxic":         "Toxic",
    "severe_toxic":  "Threat",
    "obscene":       "Harassment",
    "threat":        "Threat",
    "insult":        "Hate Speech",
    "identity_hate": "Hate Speech",
    "LABEL_0":       "Safe",
    "LABEL_1":       "Toxic",
    "NON_TOXIC":     "Safe",
    "TOXIC":         "Toxic",
    "safe":          "Safe",
    "harassment":    "Harassment",
    "hate":          "Hate Speech",
    "spam":          "Spam",
}

SEVERITY_LEVELS = {
    "Safe":       0,
    "Spam":       1,
    "Harassment": 2,
    "Hate Speech":3,
    "Toxic":      4,
    "Threat":     5,
}


def get_model():
    """Lazy-load the toxicity model (thread-safe singleton)."""
    global _model
    if _model is None:
        with _lock:
            if _model is None:
                try:
                    print("[CommentShield] Loading unitary/toxic-bert ...")
                    # top_k=None returns scores for ALL labels (replaces deprecated return_all_scores)
                    _model = pipeline(
                        "text-classification",
                        model="unitary/toxic-bert",
                        top_k=None,
                        device=-1,
                    )
                    print("[CommentShield] Model loaded OK.")
                except Exception as e:
                    print(f"[CommentShield] Primary model failed: {e}")
                    print("[CommentShield] Falling back to martin-ha/toxic-comment-model ...")
                    try:
                        _model = pipeline(
                            "text-classification",
                            model="martin-ha/toxic-comment-model",
                            top_k=None,
                            device=-1,
                        )
                        print("[CommentShield] Fallback model loaded OK.")
                    except Exception as e2:
                        print(f"[CommentShield] Fallback also failed: {e2}")
                        _model = None
    return _model


def classify_comment(text: str) -> dict:
    """
    Analyze a single comment for toxicity.
    Returns: { label, score (0-100), severity (0-5), all_scores }
    """
    if not text or not text.strip():
        return {"label": "Safe", "score": 0.0, "severity": 0, "all_scores": {}}

    model = get_model()

    # Model unavailable — use keyword fallback
    if model is None:
        return _keyword_fallback(text)

    try:
        raw = model(text[:512])

        # pipeline with top_k=None returns: [[{label, score}, ...]]
        # Flatten if nested
        scores_list = raw[0] if isinstance(raw[0], list) else raw

        all_scores = {}
        best_label = "Safe"
        best_score = 0.0

        for item in scores_list:
            raw_label = item["label"]
            score_val = float(item["score"])
            human_label = LABEL_MAP.get(raw_label, raw_label.title())
            # Keep highest score per human label
            if human_label not in all_scores or score_val > all_scores[human_label] / 100:
                all_scores[human_label] = round(score_val * 100, 2)
            if score_val > best_score:
                best_score = score_val
                best_label = human_label

        # If best score < 50%, call it Safe
        if best_score < 0.5:
            best_label = "Safe"

        return {
            "label":      best_label,
            "score":      round(best_score * 100, 2),
            "severity":   SEVERITY_LEVELS.get(best_label, 0),
            "all_scores": all_scores,
        }

    except Exception as e:
        print(f"[CommentShield] Analysis error: {e}")
        # Fall back to keyword matching so the app never fully breaks
        return _keyword_fallback(text)


def _keyword_fallback(text: str) -> dict:
    """Simple keyword-based fallback when the AI model is unavailable."""
    text_lower = text.lower()
    threat_words   = ["kill", "murder", "die", "death", "shoot", "bomb", "destroy", "hurt", "find you"]
    hate_words     = ["hate", "racist", "idiot", "stupid", "moron", "loser", "worthless"]
    toxic_words    = ["damn", "crap", "awful", "terrible", "trash"]
    spam_words     = ["buy now", "click here", "free followers", "discount", "limited offer"]

    if any(w in text_lower for w in threat_words):
        return {"label": "Threat",     "score": 85.0, "severity": 5, "all_scores": {"Threat": 85.0}}
    if any(w in text_lower for w in hate_words):
        return {"label": "Hate Speech","score": 75.0, "severity": 3, "all_scores": {"Hate Speech": 75.0}}
    if any(w in text_lower for w in spam_words):
        return {"label": "Spam",       "score": 70.0, "severity": 1, "all_scores": {"Spam": 70.0}}
    if any(w in text_lower for w in toxic_words):
        return {"label": "Toxic",      "score": 60.0, "severity": 4, "all_scores": {"Toxic": 60.0}}
    return {"label": "Safe",           "score": 5.0,  "severity": 0, "all_scores": {"Safe": 95.0}}


def classify_batch(comments: list) -> list:
    """Analyze a list of {username, comment} dicts."""
    results = []
    for item in comments:
        analysis = classify_comment(item.get("comment", ""))
        results.append({
            "username": item.get("username", "anonymous"),
            "comment":  item.get("comment", ""),
            **analysis,
        })
    return results
