"""Assemble the inference-only files required by the Hugging Face Space."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
APP_DIRS = (
    "01_machine_learning/app",
    "02_deep_learning/app",
    "03_nlp/app",
    "04_generative_ai_llms/app",
)
TRAINING_FILES = (
    "01_machine_learning/training/demand_forecasting.py",
    "02_deep_learning/training/product_image_triage.py",
    "03_nlp/training/review_sentiment.py",
    "04_generative_ai_llms/training/amazon_qa.py",
)
SQL_FILES = (
    "05_applied_systems/01_hermes_sql_assistant/app/gradio_ui.py",
    "05_applied_systems/01_hermes_sql_assistant/database/sample_company.db",
)
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def _copy_file(relative_path: str, destination: Path) -> None:
    source = ROOT_DIR / relative_path
    if not source.is_file():
        raise FileNotFoundError(f"Required Space file is missing: {source}")
    target = destination / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def build_bundle(output: Path) -> Path:
    output = output.expanduser().resolve()
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise FileExistsError(f"Refusing to overwrite a non-empty bundle: {output}")
    output.mkdir(parents=True, exist_ok=True)

    shutil.copy2(ROOT_DIR / "app.py", output / "app.py")
    shutil.copy2(ROOT_DIR / "deployment/hf-space/README.md", output / "README.md")
    shutil.copy2(
        ROOT_DIR / "deployment/hf-space/requirements.txt",
        output / "requirements.txt",
    )
    shutil.copy2(ROOT_DIR / "LICENSE", output / "LICENSE")

    for relative_path in APP_DIRS:
        source = ROOT_DIR / relative_path
        if not source.is_dir():
            raise FileNotFoundError(f"Required Space directory is missing: {source}")
        shutil.copytree(source, output / relative_path, ignore=IGNORE)

    for relative_path in (*TRAINING_FILES, *SQL_FILES):
        _copy_file(relative_path, output)

    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Create the Space bundle in this empty directory.",
    )
    args = parser.parse_args()
    print(build_bundle(args.output))


if __name__ == "__main__":
    main()
