import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import torch
from PIL import Image
from training.product_image_triage import (
    LABELS,
    ApparelClassifier,
    predict_image,
    prepare_subset,
    train_model,
)


class ApparelClassifierTests(unittest.TestCase):
    def test_classifier_returns_six_category_logits(self):
        model = ApparelClassifier(class_count=6)
        output = model(torch.zeros((2, 3, 96, 96)))
        self.assertEqual(tuple(output.shape), (2, 6))

    def test_kaggle_subset_uses_real_style_labels_and_images(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary = Path(temporary_directory)
            archive_path = temporary / "fashion.zip"
            from zipfile import ZipFile

            with ZipFile(archive_path, "w") as archive:
                image = Image.new("RGB", (10, 10), (220, 30, 30))
                image_path = temporary / "one.jpg"
                image.save(image_path)
                style_rows = ["id,articleType"]
                for index, label in enumerate(LABELS):
                    for duplicate in range(2):
                        item = index * 2 + duplicate + 1
                        style_rows.append(f"{item},{label}")
                        archive.write(image_path, f"images/{item}.jpg")
                archive.writestr("styles.csv", "\n".join(style_rows))

            output_dir = temporary / "subset"
            total = prepare_subset(archive_path, output_dir, per_class=2)
            with (output_dir / "labels.csv").open(newline="") as file:
                rows = list(csv.DictReader(file))

            self.assertEqual(total, len(LABELS) * 2)
            self.assertEqual({row["label"] for row in rows}, set(LABELS))
            self.assertTrue(all(Path(row["image_path"]).is_file() for row in rows))

    def test_trained_artifact_classifies_an_uploaded_image(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary = Path(temporary_directory)
            rows = []
            for label, color in (("Tshirts", (220, 20, 20)), ("Shirts", (20, 20, 220))):
                for index in range(4):
                    image_path = temporary / f"{label}_{index}.jpg"
                    Image.new("RGB", (20, 20), color).save(image_path)
                    rows.append(
                        {
                            "article_id": f"{label}_{index}",
                            "label": label,
                            "image_path": str(image_path),
                            "split": "train" if index < 3 else "validation",
                        }
                    )
            with (temporary / "labels.csv").open("w", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)

            artifact = temporary / "model.pt"
            with patch("training.product_image_triage.IMAGE_SIZE", 32):
                metrics = train_model(temporary, artifact, epochs=1)
                predictions = predict_image(rows[0]["image_path"], artifact)

            self.assertTrue(0 <= metrics["accuracy"] <= 1)
            self.assertEqual({label for label, _ in predictions}, {"Tshirts", "Shirts"})
            self.assertAlmostEqual(sum(score for _, score in predictions), 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
