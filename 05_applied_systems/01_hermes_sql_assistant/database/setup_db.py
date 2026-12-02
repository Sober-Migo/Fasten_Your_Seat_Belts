"""Build a queryable SQLite database from the bundled Kaggle Online Retail data."""

from __future__ import annotations

import csv
import io
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

DATABASE_DIR = Path(__file__).resolve().parent
ARCHIVE_PATH = DATABASE_DIR / "online-retail.zip"
DB_PATH = DATABASE_DIR / "online_retail.sqlite"
SOURCE_CSV = "Online_Retail.csv"


def build_db(
    archive_path: str | Path = ARCHIVE_PATH,
    database_path: str | Path = DB_PATH,
) -> int:
    """Create the full transaction table and return the imported source-row count."""
    source_archive = Path(archive_path)
    if not source_archive.is_file():
        raise FileNotFoundError(
            f"Kaggle archive not found at {source_archive}. "
            "Run database/download_dataset.py first."
        )

    destination = Path(database_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=destination.parent,
        prefix=f".{destination.name}.",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary_path = Path(temporary.name)

    imported_rows = 0
    try:
        with ZipFile(source_archive) as archive:
            csv_name = next(
                (
                    name
                    for name in archive.namelist()
                    if Path(name).name == SOURCE_CSV
                ),
                None,
            )
            if csv_name is None:
                raise ValueError(
                    f"Kaggle archive does not contain {SOURCE_CSV}."
                )
            with archive.open(csv_name) as raw_csv:
                reader = csv.DictReader(
                    io.TextIOWrapper(raw_csv, encoding="cp1252", newline="")
                )
                required = {
                    "InvoiceNo",
                    "StockCode",
                    "Description",
                    "Quantity",
                    "InvoiceDate",
                    "UnitPrice",
                    "CustomerID",
                    "Country",
                }
                missing = required.difference(reader.fieldnames or [])
                if missing:
                    raise ValueError(
                        f"Online Retail CSV is missing columns: {', '.join(sorted(missing))}"
                    )

                connection = sqlite3.connect(temporary_path)
                try:
                    connection.execute(
                        """
                        CREATE TABLE transactions (
                            invoice_no TEXT NOT NULL,
                            stock_code TEXT NOT NULL,
                            description TEXT,
                            quantity INTEGER NOT NULL,
                            invoice_date TEXT NOT NULL,
                            unit_price REAL NOT NULL,
                            customer_id INTEGER,
                            country TEXT NOT NULL
                        )
                        """
                    )
                    batch = []
                    for row in reader:
                        invoice_date = datetime.strptime(
                            row["InvoiceDate"].strip(), "%m/%d/%y %H:%M"
                        ).strftime("%Y-%m-%d %H:%M:%S")
                        customer_id = row["CustomerID"].strip()
                        batch.append(
                            (
                                row["InvoiceNo"].strip(),
                                row["StockCode"].strip(),
                                (row["Description"] or "").strip() or None,
                                int(row["Quantity"]),
                                invoice_date,
                                float(row["UnitPrice"]),
                                int(float(customer_id)) if customer_id else None,
                                row["Country"].strip(),
                            )
                        )
                        if len(batch) == 5000:
                            connection.executemany(
                                """
                                INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                batch,
                            )
                            imported_rows += len(batch)
                            batch.clear()

                    if batch:
                        connection.executemany(
                            "INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            batch,
                        )
                        imported_rows += len(batch)

                    connection.executescript(
                        """
                        CREATE INDEX idx_transactions_invoice_date
                            ON transactions(invoice_date);
                        CREATE INDEX idx_transactions_country
                            ON transactions(country);
                        CREATE INDEX idx_transactions_stock_code
                            ON transactions(stock_code);
                        """
                    )
                    connection.commit()
                finally:
                    connection.close()

        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)
    return imported_rows


if __name__ == "__main__":
    count = build_db()
    print(f"Imported {count:,} Kaggle transactions into {DB_PATH}")
