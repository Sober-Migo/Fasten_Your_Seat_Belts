import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from training.download_kaggle_data import download_and_prepare


class WalmartDownloaderTests(unittest.TestCase):
    def test_extracts_the_source_csv_from_a_kaggle_archive(self):
        archive = BytesIO()
        with ZipFile(archive, "w", ZIP_DEFLATED) as zipped:
            zipped.writestr("walmart_cleaned.csv", "Store,Date\n1,2010-01-01\n")
        archive.seek(0)

        with tempfile.TemporaryDirectory() as temporary_directory:
            destination = Path(temporary_directory) / "walmart.csv"
            with patch("training.download_kaggle_data.urlopen") as open_url:
                open_url.return_value.__enter__.return_value.read.return_value = archive.read()
                count = download_and_prepare(destination)

            self.assertEqual(count, 1)
            self.assertEqual(destination.read_text(), "Store,Date\n1,2010-01-01\n")


if __name__ == "__main__":
    unittest.main()
