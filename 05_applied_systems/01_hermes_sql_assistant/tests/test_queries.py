import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.executor import get_connection, run_query
from database.setup_db import build_db

DB_PATH = PROJECT_ROOT / "database" / "online_retail.sqlite"


class OnlineRetailQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DB_PATH.is_file():
            build_db(database_path=DB_PATH)

    def setUp(self):
        self.connection = get_connection(DB_PATH)

    def tearDown(self):
        self.connection.close()

    def test_database_contains_the_full_source_transactions(self):
        rows = self.connection.execute(
            "SELECT COUNT(*), MIN(invoice_date), MAX(invoice_date) FROM transactions"
        ).fetchone()
        self.assertEqual(rows[0], 541_909)
        self.assertEqual(rows[1], "2010-12-01 08:26:00")
        self.assertEqual(rows[2], "2011-12-09 12:50:00")

    def test_database_builder_imports_the_bundled_kaggle_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary_db = Path(directory) / "online_retail.sqlite"
            imported_rows = build_db(database_path=temporary_db)
            with sqlite3.connect(temporary_db) as connection:
                row_count = connection.execute(
                    "SELECT COUNT(*) FROM transactions"
                ).fetchone()[0]
        self.assertEqual(imported_rows, 541_909)
        self.assertEqual(row_count, 541_909)

    def test_total_revenue_excludes_returns_and_cancellations(self):
        columns, rows = run_query(
            self.connection,
            """
            SELECT ROUND(SUM(quantity * unit_price), 2) AS revenue_gbp,
                   COUNT(DISTINCT invoice_no) AS invoice_count
            FROM transactions
            WHERE invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0
            """,
        )
        self.assertEqual(columns, ["revenue_gbp", "invoice_count"])
        self.assertEqual(rows[0], (10_666_684.54, 19_960))

    def test_top_country_is_the_united_kingdom(self):
        _, rows = run_query(
            self.connection,
            """
            SELECT country, ROUND(SUM(quantity * unit_price), 2) AS revenue_gbp
            FROM transactions
            WHERE invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0
            GROUP BY country ORDER BY revenue_gbp DESC LIMIT 3
            """,
        )
        self.assertEqual(rows[0][0], "United Kingdom")
        self.assertAlmostEqual(rows[0][1], 9_025_222.08)

    def test_write_queries_are_rejected(self):
        for query in (
            "DELETE FROM transactions",
            "CREATE TABLE unexpected (id INTEGER)",
            "UPDATE transactions SET quantity = 0",
        ):
            with self.subTest(query=query):
                with self.assertRaisesRegex(ValueError, "Only read-only SELECT"):
                    run_query(self.connection, query)


if __name__ == "__main__":
    unittest.main()
