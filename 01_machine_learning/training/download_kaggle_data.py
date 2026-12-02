"""Download the public Walmart store-sales dataset from Kaggle."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT_DIR = Path(__file__).resolve().parents[2]
DOWNLOAD_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "ujjwalchowdhury/walmartcleaned?datasetVersionNumber=1"
)
OUTPUT_PATH = ROOT_DIR / "data" / "kaggle" / "walmart_cleaned.csv"


def download_and_prepare(output_path: str | Path = OUTPUT_PATH) -> int:
    """Extract the source CSV atomically and return its number of data rows."""
    with urlopen(DOWNLOAD_URL, timeout=120) as response:
        archive_bytes = response.read()
    with ZipFile(BytesIO(archive_bytes)) as archive:
        csv_name = next(
            (
                name
                for name in archive.namelist()
                if Path(name).name == "walmart_cleaned.csv"
            ),
            None,
        )
        if csv_name is None:
            raise ValueError("Kaggle archive does not contain walmart_cleaned.csv.")
        data = archive.read(csv_name)

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="wb",
        dir=destination.parent,
        prefix=f".{destination.name}.",
        delete=False,
    ) as temporary:
        temporary_path = Path(temporary.name)
    try:
        temporary_path.write_bytes(data)
        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)
    return max(0, data.count(b"\n") - 1)


if __name__ == "__main__":
    count = download_and_prepare()
    print(f"Downloaded {count:,} Walmart department-week rows to {OUTPUT_PATH}")
