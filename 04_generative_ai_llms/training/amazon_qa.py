"""Build a compact, real-data Q&A knowledge base from Kaggle records."""

from __future__ import annotations

import argparse
import ast
import csv
import gzip
import random
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_ARCHIVE = ROOT_DIR / "data" / "kaggle" / "amazon-cellphones-qa-v28.zip"
DEFAULT_KNOWLEDGE_BASE = (
    ROOT_DIR / "04_generative_ai_llms" / "app" / "artifacts" / "product_qa.csv.gz"
)
FIELDS = ("asin", "question", "answer", "questionType")


def build_knowledge_base(
    archive_path: str | Path = DEFAULT_ARCHIVE,
    output_path: str | Path = DEFAULT_KNOWLEDGE_BASE,
    max_rows: int = 20_000,
    seed: int = 42,
) -> int:
    """Select a deterministic sample of real answered product questions."""
    if max_rows < 1:
        raise ValueError("max_rows must be positive.")
    archive_path = Path(archive_path)
    if not archive_path.is_file():
        raise FileNotFoundError(
            f"Amazon Q&A archive not found at {archive_path}. "
            "Run training/download_kaggle_data.py first."
        )
    with ZipFile(archive_path) as archive:
        data_name = next(
            (
                name
                for name in archive.namelist()
                if Path(name).suffix.lower() in {".json", ".txt"}
            ),
            None,
        )
        if data_name is None:
            raise ValueError("Kaggle archive does not contain its Q&A text file.")
        records = []
        seen = set()
        with archive.open(data_name) as source:
            for line_number, raw_line in enumerate(source, start=1):
                if not raw_line.strip():
                    continue
                try:
                    row = ast.literal_eval(raw_line.decode("utf-8"))
                except (SyntaxError, ValueError, UnicodeDecodeError) as error:
                    raise ValueError(
                        f"Invalid Q&A record at source line {line_number}."
                    ) from error
                if not isinstance(row, dict):
                    raise TypeError(
                        f"Expected a record object at source line {line_number}."
                    )
                question = str(row.get("question") or "").strip()
                answer = str(row.get("answer") or "").strip()
                asin = str(row.get("asin") or "").strip()
                key = (asin, question.casefold(), answer.casefold())
                if not question or not answer or key in seen:
                    continue
                seen.add(key)
                records.append(
                    {
                        "asin": asin or "unknown",
                        "question": question,
                        "answer": answer,
                        "questionType": str(row.get("questionType") or ""),
                    }
                )

    rng = random.Random(seed)
    if len(records) > max_rows:
        records = rng.sample(records, max_rows)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="wb", dir=destination.parent, prefix=f".{destination.name}.", delete=False
    ) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with gzip.open(temporary_path, "wt", encoding="utf-8", newline="") as compressed:
            writer = csv.DictWriter(compressed, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(records)
        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--max-rows", type=int, default=20_000)
    args = parser.parse_args()
    count = build_knowledge_base(args.archive, max_rows=args.max_rows)
    print(f"Prepared {count:,} real answered product questions.")
    print(f"Knowledge base: {DEFAULT_KNOWLEDGE_BASE}")


if __name__ == "__main__":
    main()
