"""Customer-facing apparel category prediction."""

from __future__ import annotations

import importlib.util
import os
import sys
from functools import cache
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
TRAINING_PATH = PROJECT_DIR / "training" / "product_image_triage.py"


@cache
def _training():
    spec = importlib.util.spec_from_file_location(
        "fashion_product_training", TRAINING_PATH
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load training module at {TRAINING_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_SPACE_CLASSIFIER = (
    _training().load_classifier(device="cuda")
    if os.getenv("SPACES_ZERO_GPU") == "1"
    else None
)


def classify_apparel(
    image_path: str | None, device: str = "cpu"
) -> tuple[str, list[list[object]]]:
    if not image_path:
        return "Please upload or select a product photo first.", []
    classifier = _SPACE_CLASSIFIER if device == "cuda" else None
    predictions = _training().predict_image(
        image_path, device=device, classifier=classifier
    )
    best_label, score = predictions[0]
    summary = (
        f"### Predicted catalog category: **{best_label}** "
        f"(highest softmax score: {score:.1%})\n\n"
        "This model classifies six categories from catalog-style product photos. "
        "Scores are not calibrated confidence estimates. It is not a quality, "
        "damage, authenticity, or safety inspector."
    )
    return summary, [[label, round(score, 4)] for label, score in predictions]


def classify_apparel_labels(
    image_path: str | None, device: str = "cpu"
) -> tuple[str, dict[str, float]]:
    if not image_path:
        return "Please upload or select a product photo first.", {}
    classifier = _SPACE_CLASSIFIER if device == "cuda" else None
    predictions = _training().predict_image(
        image_path, device=device, classifier=classifier
    )
    best_label, score = predictions[0]
    summary = (
        f"### Predicted catalog category: **{best_label}** "
        f"(highest softmax score: {score:.1%})\n\n"
        "This model classifies six categories from catalog-style product photos. "
        "Scores are not calibrated confidence estimates. It is not a quality, "
        "damage, authenticity, or safety inspector."
    )
    return summary, {label: float(score) for label, score in predictions}
