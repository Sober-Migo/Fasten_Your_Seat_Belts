"""Train review sentiment classification on real clothing reviews."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DATA = ROOT_DIR / "data" / "kaggle" / "Womens Clothing E-Commerce Reviews.csv"
DEFAULT_ARTIFACT = (
    ROOT_DIR / "03_nlp" / "app" / "artifacts" / "review_sentiment.joblib"
)


def label_rating(rating: int | str) -> str | None:
    """Map extreme ratings to sentiment; leave neutral 3-star reviews unlabeled."""
    value = int(rating)
    if value <= 2:
        return "negative"
    if value >= 4:
        return "positive"
    return None


def load_reviews(csv_path: str | Path = DEFAULT_DATA) -> tuple[list[str], list[str]]:
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Review dataset not found at {path}. Run training/download_kaggle_data.py first."
        )
    texts: list[str] = []
    labels: list[str] = []
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not {"Review Text", "Rating"}.issubset(reader.fieldnames):
            raise ValueError("Expected 'Review Text' and 'Rating' columns in the CSV.")
        for row in reader:
            text = (row.get("Review Text") or "").strip()
            label = label_rating(row.get("Rating") or "")
            if text and label:
                texts.append(text)
                labels.append(label)
    if len(set(labels)) < 2:
        raise ValueError("The dataset must contain both positive and negative reviews.")
    return texts, labels


def train_evaluate(
    csv_path: str | Path = DEFAULT_DATA,
    artifact_path: str | Path = DEFAULT_ARTIFACT,
    seed: int = 42,
) -> dict[str, Any]:
    texts, labels = load_reviews(csv_path)
    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=seed, stratify=labels
    )
    model = make_pipeline(
        TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=50_000,
            sublinear_tf=True,
            stop_words="english",
        ),
        LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed),
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    report = classification_report(
        y_test, predictions, labels=["negative", "positive"], output_dict=True
    )
    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "macro_f1": float(f1_score(y_test, predictions, average="macro")),
        "train_rows": len(x_train),
        "test_rows": len(x_test),
        "negative_precision": float(report["negative"]["precision"]),
        "negative_recall": float(report["negative"]["recall"]),
        "positive_precision": float(report["positive"]["precision"]),
        "positive_recall": float(report["positive"]["recall"]),
    }

    final_model = make_pipeline(
        TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=50_000,
            sublinear_tf=True,
            stop_words="english",
        ),
        LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed),
    )
    final_model.fit(texts, labels)
    destination = Path(artifact_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": final_model, "metrics": metrics}, destination)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    metrics = train_evaluate(args.csv, seed=args.seed)
    print("Women's E-Commerce Clothing Reviews | positive/negative sentiment")
    print(f"Stratified holdout: {metrics['train_rows']:,} train / {metrics['test_rows']:,} test")
    print(f"Accuracy: {metrics['accuracy']:.1%} | macro F1: {metrics['macro_f1']:.3f}")
    print(f"Negative recall: {metrics['negative_recall']:.1%}")
    print(f"Saved trained product model to {DEFAULT_ARTIFACT}")
    print("Neutral 3-star reviews were excluded; predictions require human review.")


if __name__ == "__main__":
    main()
