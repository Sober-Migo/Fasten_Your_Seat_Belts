"""Download the CC0 Amazon Cell Phones and Accessories Q&A dataset."""

from __future__ import annotations

from pathlib import Path
from urllib.request import urlopen

ROOT_DIR = Path(__file__).resolve().parents[2]
DOWNLOAD_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "validmodel/amazon-top-cell-phones-and-accessories-qa?datasetVersionNumber=28"
)
OUTPUT_PATH = ROOT_DIR / "data" / "kaggle" / "amazon-cellphones-qa-v28.zip"


def download_archive(output_path: str | Path = OUTPUT_PATH) -> Path:
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    try:
        with urlopen(DOWNLOAD_URL, timeout=120) as response, temporary.open("wb") as file:
            while chunk := response.read(1024 * 1024):
                file.write(chunk)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


if __name__ == "__main__":
    print(f"Downloaded Amazon product Q&A archive to {download_archive()}")
