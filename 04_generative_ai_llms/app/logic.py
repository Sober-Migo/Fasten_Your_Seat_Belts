"""Customer-facing retrieval over real Amazon product question-and-answer data."""

from __future__ import annotations

import csv
import gzip
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sklearn.feature_extraction.text import TfidfVectorizer

KNOWLEDGE_BASE = (
    Path(__file__).resolve().parent / "artifacts" / "product_qa.csv.gz"
)
MIN_SIMILARITY = 0.08


@lru_cache(maxsize=2)
def _load_index(path: str, include_hybrid: bool = True) -> dict[str, Any]:
    from sklearn.feature_extraction.text import TfidfVectorizer

    knowledge_path = Path(path)
    if not knowledge_path.is_file():
        raise FileNotFoundError(
            f"Product Q&A knowledge base not found at {knowledge_path}. "
            "Run training/amazon_qa.py first."
        )
    with gzip.open(knowledge_path, "rt", encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))
    if not records:
        raise ValueError(f"Product Q&A knowledge base is empty: {knowledge_path}")
    documents = [f"{row['question']} {row['answer']}" for row in records]

    word_vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=50_000 if include_hybrid else 30_000,
        sublinear_tf=True,
    )
    word_matrix = word_vectorizer.fit_transform(documents)

    index = {
        "records": records,
        "word_vectorizer": word_vectorizer,
        "word_matrix": word_matrix,
        "char_vectorizer": None,
        "char_matrix": None,
        "lsa_svd": None,
        "lsa_norm": None,
        "lsa_matrix": None,
    }
    if not include_hybrid:
        return index

    from sklearn.decomposition import TruncatedSVD
    from sklearn.preprocessing import Normalizer

    char_vectorizer = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(3, 5), max_features=40_000, sublinear_tf=True
    )
    char_matrix = char_vectorizer.fit_transform(documents)

    lsa_svd = None
    lsa_norm = None
    lsa_matrix = None
    if len(records) >= 200 and word_matrix.shape[1] >= 128:
        lsa_svd = TruncatedSVD(n_components=96, random_state=42)
        lsa_norm = Normalizer(copy=False)
        lsa_matrix = lsa_norm.fit_transform(lsa_svd.fit_transform(word_matrix))

    index.update(
        {
            "char_vectorizer": char_vectorizer,
            "char_matrix": char_matrix,
            "lsa_svd": lsa_svd,
            "lsa_norm": lsa_norm,
            "lsa_matrix": lsa_matrix,
        }
    )
    return index


def retrieve(
    question: str,
    top_k: int = 3,
    knowledge_path: str | Path = KNOWLEDGE_BASE,
    mode: str = "hybrid",
) -> list[dict[str, str | float]]:
    if top_k < 1:
        raise ValueError("top_k must be positive.")
    if mode not in {"hybrid", "lexical"}:
        raise ValueError("mode must be 'hybrid' or 'lexical'.")
    query = question.strip()
    if not query:
        return []
    index = _load_index(
        str(Path(knowledge_path).resolve()), include_hybrid=mode == "hybrid"
    )
    records = index["records"]

    word_q = index["word_vectorizer"].transform([query])
    word_scores = (index["word_matrix"] @ word_q.T).toarray().ravel()

    if mode == "lexical":
        scores = word_scores
    else:
        char_q = index["char_vectorizer"].transform([query])
        char_scores = (index["char_matrix"] @ char_q.T).toarray().ravel()
        # Only count character-ngram similarity when there is at least some lexical overlap
        effective_char = char_scores * (word_scores > 0)
        if index["lsa_matrix"] is not None:
            lsa_q = index["lsa_norm"].transform(index["lsa_svd"].transform(word_q))
            lsa_scores = (index["lsa_matrix"] @ lsa_q.T).ravel().clip(min=0.0)
            scores = 0.55 * word_scores + 0.25 * effective_char + 0.20 * lsa_scores
        else:
            scores = 0.70 * word_scores + 0.30 * effective_char

    indices = scores.argsort()[::-1]
    return [
        {**records[int(idx)], "similarity": float(scores[idx])}
        for idx in indices[:top_k]
        if scores[idx] >= MIN_SIMILARITY
    ]


def answer_product_question(
    question: str,
    knowledge_path: str | Path = KNOWLEDGE_BASE,
    mode: str = "hybrid",
) -> tuple[str, list[list[object]]]:
    if not question or not question.strip():
        return "Please enter a product question.", []
    matches = retrieve(question, knowledge_path=knowledge_path, mode=mode)
    if not matches:
        message = (
            "No sufficiently relevant answered question was found. "
            "Please contact the product seller; this app will not invent an answer."
        )
        return message, []
    rows = []
    for match in matches:
        rows.append(
            [
                match["asin"],
                match["question"],
                match["answer"],
                round(float(match["similarity"]), 3),
            ]
        )
    mode_label = "hybrid lexical + semantic (LSA)" if mode == "hybrid" else "lexical TF-IDF"
    summary = (
        f"Found {len(matches)} similar answered question(s) using **{mode_label}** search "
        "in real Amazon product Q&A records. These are historical community answers, not "
        "verified manufacturer specifications. Confirm important details with the seller."
    )
    return summary, rows
