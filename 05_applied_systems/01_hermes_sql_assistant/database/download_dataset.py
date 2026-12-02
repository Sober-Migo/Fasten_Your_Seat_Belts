"""Download the CC0 Online Retail transactions dataset from Kaggle."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import ZipFile

DATABASE_DIR = Path(__file__).resolve().parent
ARCHIVE_PATH = DATABASE_DIR / "online-retail.zip"
DOWNLOAD_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "tunguz/online-retail?datasetVersionNumber=1"
)


def download_dataset(output_path: str | Path = ARCHIVE_PATH) -> int:
    """Download and validate the Kaggle archive; return its compressed byte size."""
    with urlopen(DOWNLOAD_URL, timeout=120) as response:
        archive_bytes = response.read()

    with ZipFile(BytesIO(archive_bytes)) as archive:
        if not any(Path(name).name == "Online_Retail.csv" for name in archive.namelist()):
            raise ValueError("Kaggle archive does not contain Online_Retail.csv.")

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
        temporary_path.write_bytes(archive_bytes)
        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)
    return len(archive_bytes)


if __name__ == "__main__":
    size = download_dataset()
    print(f"Downloaded {size:,} bytes of Kaggle Online Retail data to {ARCHIVE_PATH}")
