"""Customer-facing review sentiment classification."""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import Any

ARTIFACT_PATH = (
    Path(__file__).resolve().parent / "artifacts" / "review_sentiment.joblib"
)
UNCERTAIN_THRESHOLD = 0.65


@cache
def _load_artifact() -> dict[str, Any]:
    if not ARTIFACT_PATH.is_file():
        raise FileNotFoundError(
            f"Review model not found at {ARTIFACT_PATH}. "
            "Run training/review_sentiment.py first."
        )
    import joblib

    return joblib.load(ARTIFACT_PATH)


def _top_contributing_phrases(
    pipeline: Any, text: str, top_k: int = 3
) -> tuple[list[str], list[str]]:
    """Return top positive and negative n-grams driving the linear sentiment score."""
    vectorizer = pipeline.named_steps.get("tfidfvectorizer")
    classifier = pipeline.named_steps.get("logisticregression")
    if vectorizer is None or classifier is None:
        return [], []
    features = vectorizer.transform([text])
    if features.nnz == 0:
        return [], []
    names = vectorizer.get_feature_names_out()
    coefs = classifier.coef_[0]
    classes = list(classifier.classes_)
    pos_sign = 1.0 if classes[1] == "positive" else -1.0
    contributions = [
        (names[idx], float(features[0, idx] * coefs[idx] * pos_sign))
        for idx in features.indices
    ]
    positive = [
        term for term, score in sorted(contributions, key=lambda x: x[1], reverse=True)
        if score > 0
    ][:top_k]
    negative = [
        term for term, score in sorted(contributions, key=lambda x: x[1])
        if score < 0
    ][:top_k]
    return positive, negative


def classify_review(text: str) -> str:
    if not text or not text.strip():
        return "Please enter a review."
    cleaned = text.strip()
    artifact = _load_artifact()
    pipeline = artifact["model"]
    probabilities = pipeline.predict_proba([cleaned])[0]
    classes = pipeline.classes_
    index = int(probabilities.argmax())
    confidence = float(probabilities[index])
    predicted = str(classes[index])

    if confidence < UNCERTAIN_THRESHOLD:
        headline = (
            f"### Mixed / Uncertain sentiment — Manual Review Recommended "
            f"(lean: {predicted}, {confidence:.1%})"
        )
    else:
        headline = f"### {predicted.title()} sentiment (model score: {confidence:.1%})"

    positive_terms, negative_terms = _top_contributing_phrases(pipeline, cleaned)
    signals = []
    if positive_terms:
        signals.append(f"- **Positive signals:** {', '.join(f'`{t}`' for t in positive_terms)}")
    if negative_terms:
        signals.append(f"- **Negative signals:** {', '.join(f'`{t}`' for t in negative_terms)}")
    signals_block = "\n".join(signals) + "\n\n" if signals else ""

    return (
        f"{headline}\n\n"
        f"{signals_block}"
        "Based on real, anonymized clothing reviews. Ratings of 3 were excluded "
        "from training. The score is not a calibrated probability. Treat it as a "
        "triage signal, not a verdict; staff should read the original feedback."
    )
