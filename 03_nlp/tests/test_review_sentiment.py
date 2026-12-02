import csv
import tempfile
import unittest
from pathlib import Path

from training.review_sentiment import label_rating, load_reviews


class ReviewSentimentTests(unittest.TestCase):
    def test_rating_labels_keep_neutral_reviews_out_of_binary_training(self):
        self.assertEqual(label_rating(1), "negative")
        self.assertEqual(label_rating(2), "negative")
        self.assertIsNone(label_rating(3))
        self.assertEqual(label_rating(4), "positive")
        self.assertEqual(label_rating(5), "positive")

    def test_loader_discards_missing_text_and_neutral_ratings(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "reviews.csv"
            with path.open("w", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=["Review Text", "Rating"])
                writer.writeheader()
                writer.writerows(
                    [
                        {"Review Text": "Excellent fit", "Rating": 5},
                        {"Review Text": "Poor quality", "Rating": 1},
                        {"Review Text": "Average", "Rating": 3},
                        {"Review Text": "", "Rating": 4},
                    ]
                )
            texts, labels = load_reviews(path)
        self.assertEqual(texts, ["Excellent fit", "Poor quality"])
        self.assertEqual(labels, ["positive", "negative"])


if __name__ == "__main__":
    unittest.main()
