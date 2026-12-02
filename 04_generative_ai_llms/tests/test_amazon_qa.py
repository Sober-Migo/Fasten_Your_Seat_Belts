import csv
import gzip
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from app.logic import answer_product_question, retrieve
from training.amazon_qa import build_knowledge_base


class AmazonProductQATests(unittest.TestCase):
    def test_builds_compressed_knowledge_base_from_real_record_format(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary = Path(temporary_directory)
            archive = temporary / "qa.zip"
            with ZipFile(archive, "w") as zipped:
                zipped.writestr(
                    "qa.json",
                    "\n".join(
                        [
                            repr({"asin": "P1", "question": "Does it fit?", "answer": "Yes."}),
                            repr({"asin": "P1", "question": "Does it fit?", "answer": "Yes."}),
                            repr({"asin": "P2", "question": "Is it waterproof?", "answer": "No."}),
                        ]
                    ),
                )
            output = temporary / "knowledge.csv.gz"
            count = build_knowledge_base(archive, output, max_rows=10)

            self.assertEqual(count, 2)
            with gzip.open(output, "rt", encoding="utf-8") as file:
                records = list(csv.DictReader(file))
            self.assertEqual({row["asin"] for row in records}, {"P1", "P2"})

    def test_retrieval_returns_actual_answers_and_no_match_is_explicit(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "knowledge.csv.gz"
            with gzip.open(path, "wt", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(
                    file, fieldnames=["asin", "question", "answer", "questionType"]
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "asin": "P1",
                        "question": "Does this phone accept a SIM card?",
                        "answer": "Yes, it accepts a micro SIM card.",
                        "questionType": "yes/no",
                    }
                )
                writer.writerow(
                    {
                        "asin": "P2",
                        "question": "How long is the charging cable?",
                        "answer": "The cable is one meter long.",
                        "questionType": "open-ended",
                    }
                )

            matches = retrieve("Can I use a SIM card in the phone?", knowledge_path=path)
            summary, rows = answer_product_question(
                "Can I use a SIM card in the phone?", knowledge_path=path
            )
            unknown, no_rows = answer_product_question(
                "What is the warranty in Antarctica?", knowledge_path=path
            )

        self.assertEqual(matches[0]["asin"], "P1")
        self.assertIn("micro SIM card", rows[0][2])
        self.assertIn("historical community answers", summary)
        self.assertIn("will not invent", unknown)
        self.assertEqual(no_rows, [])


if __name__ == "__main__":
    unittest.main()
