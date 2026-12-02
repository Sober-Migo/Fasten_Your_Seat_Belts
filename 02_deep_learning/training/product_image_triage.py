"""Train an apparel image classifier on labeled Kaggle product photographs."""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_ARCHIVE = ROOT_DIR / "data" / "kaggle" / "fashion-product-images-small-v1.zip"
DEFAULT_DATA_DIR = ROOT_DIR / "data" / "kaggle" / "fashion-product-subset"
DEFAULT_ARTIFACT = (
    ROOT_DIR / "02_deep_learning" / "app" / "artifacts" / "apparel_classifier.pt"
)
LABELS = (
    "Tshirts",
    "Shirts",
    "Casual Shoes",
    "Watches",
    "Sports Shoes",
    "Kurtas",
)
IMAGE_SIZE = 96


def prepare_subset(
    archive_path: str | Path = DEFAULT_ARCHIVE,
    output_dir: str | Path = DEFAULT_DATA_DIR,
    per_class: int = 180,
    seed: int = 42,
) -> int:
    """Extract a balanced, labeled subset without unpacking the full archive."""
    if per_class < 2:
        raise ValueError("per_class must be at least 2.")
    archive_path = Path(archive_path)
    if not archive_path.is_file():
        raise FileNotFoundError(
            f"Fashion archive not found at {archive_path}. "
            "Run training/download_kaggle_data.py first."
        )
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive_path) as archive:
        styles_name = next(
            (name for name in archive.namelist() if Path(name).name == "styles.csv"),
            None,
        )
        if styles_name is None:
            raise ValueError("Fashion archive does not contain styles.csv.")
        with archive.open(styles_name) as styles_file:
            reader = csv.DictReader(line.decode("utf-8-sig") for line in styles_file)
            samples = {label: [] for label in LABELS}
            seen = set()
            for row in reader:
                article_id = (row.get("id") or "").strip()
                label = (row.get("articleType") or "").strip()
                if label not in samples or not article_id or article_id in seen:
                    continue
                image_name = f"images/{article_id}.jpg"
                try:
                    archive.getinfo(image_name)
                except KeyError:
                    continue
                samples[label].append((article_id, image_name))
                seen.add(article_id)
        if any(len(rows) < 2 for rows in samples.values()):
            raise ValueError("Kaggle archive is missing one or more requested categories.")

        with (destination / "labels.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file, fieldnames=["article_id", "label", "image_path", "split"]
            )
            writer.writeheader()
            total = 0
            for label, rows in samples.items():
                rng = random.Random(f"{seed}:{label}")
                rows = sorted(rows)
                rng.shuffle(rows)
                selected = rows[:per_class]
                split_at = max(1, int(len(selected) * 0.8))
                for index, (article_id, image_name) in enumerate(selected):
                    image_path = destination / f"{article_id}.jpg"
                    if not image_path.is_file():
                        image_path.write_bytes(archive.read(image_name))
                    writer.writerow(
                        {
                            "article_id": article_id,
                            "label": label,
                            "image_path": str(image_path),
                            "split": "train" if index < split_at else "validation",
                        }
                    )
                    total += 1
    return total


class ApparelDataset(Dataset):
    def __init__(self, rows: list[dict[str, str]], labels: tuple[str, ...]):
        self.rows = rows
        self.label_to_index = {label: index for index, label in enumerate(labels)}

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor]:
        row = self.rows[index]
        with Image.open(row["image_path"]) as image:
            image = image.convert("RGB").resize((IMAGE_SIZE, IMAGE_SIZE))
            pixels = np.asarray(image, dtype=np.float32) / 255.0
        pixels = (pixels - 0.5) / 0.5
        tensor = torch.from_numpy(pixels.transpose(2, 0, 1).copy())
        if self.rows[index].get("split") == "train" and random.random() < 0.5:
            tensor = tensor.flip(-1)
        return tensor, torch.tensor(self.label_to_index[row["label"]])


class ApparelClassifier(nn.Module):
    def __init__(self, class_count: int):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 16, kernel_size=3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(64, 96, kernel_size=3, padding=1),
            nn.BatchNorm2d(96),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.classifier = nn.Sequential(
            nn.Dropout(p=0.2),
            nn.Linear(96, class_count),
        )

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(images).flatten(1))


def _read_rows(dataset_dir: str | Path) -> list[dict[str, str]]:
    labels_path = Path(dataset_dir) / "labels.csv"
    if not labels_path.is_file():
        raise FileNotFoundError(
            f"Training labels not found at {labels_path}. "
            "Run prepare_subset() or training/download_kaggle_data.py."
        )
    with labels_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        if not Path(row["image_path"]).is_file():
            raise FileNotFoundError(f"Training image is missing: {row['image_path']}")
    return rows


def train_model(
    dataset_dir: str | Path = DEFAULT_DATA_DIR,
    artifact_path: str | Path = DEFAULT_ARTIFACT,
    epochs: int = 20,
    seed: int = 42,
) -> dict[str, Any]:
    if epochs < 1:
        raise ValueError("epochs must be positive.")
    rows = _read_rows(dataset_dir)
    labels = tuple(sorted({row["label"] for row in rows}))
    train_rows = [row for row in rows if row["split"] == "train"]
    validation_rows = [row for row in rows if row["split"] == "validation"]
    if not train_rows or not validation_rows:
        raise ValueError("Both train and validation image splits are required.")

    torch.manual_seed(seed)
    random.seed(seed)
    torch.set_num_threads(min(2, torch.get_num_threads()))
    train_loader = DataLoader(
        ApparelDataset(train_rows, labels), batch_size=32, shuffle=True
    )
    validation_loader = DataLoader(
        ApparelDataset(validation_rows, labels), batch_size=32, shuffle=False
    )
    model = ApparelClassifier(len(labels))
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0015, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    loss_function = nn.CrossEntropyLoss()

    best_accuracy = -1.0
    best_state: dict[str, Any] | None = None
    best_total = 0
    for _ in range(epochs):
        model.train()
        for images, targets in train_loader:
            optimizer.zero_grad()
            loss = loss_function(model(images), targets)
            loss.backward()
            optimizer.step()
        scheduler.step()

        model.eval()
        correct = total = 0
        with torch.no_grad():
            for images, targets in validation_loader:
                predictions = model(images).argmax(dim=1)
                correct += int((predictions == targets).sum())
                total += len(targets)
        accuracy = correct / total
        if accuracy >= best_accuracy:
            best_accuracy = accuracy
            best_total = total
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    metrics = {
        "accuracy": best_accuracy,
        "train_rows": len(train_rows),
        "validation_rows": best_total,
        "classes": list(labels),
    }
    output = Path(artifact_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "state_dict": best_state or model.state_dict(),
            "classes": list(labels),
            "image_size": IMAGE_SIZE,
            "metrics": metrics,
        },
        output,
    )
    return metrics


def load_classifier(
    artifact_path: str | Path = DEFAULT_ARTIFACT, device: str = "cpu"
) -> tuple[ApparelClassifier, tuple[str, ...], int]:
    artifact_path = Path(artifact_path)
    if not artifact_path.is_file():
        raise FileNotFoundError(
            f"Classifier model not found at {artifact_path}. "
            "Run training/product_image_triage.py first."
        )
    payload = torch.load(artifact_path, map_location="cpu", weights_only=True)
    labels = tuple(payload["classes"])
    model = ApparelClassifier(len(labels))
    model.load_state_dict(payload["state_dict"])
    model.to(device)
    model.eval()
    return model, labels, payload["image_size"]


def predict_image(
    image_path: str | Path,
    artifact_path: str | Path = DEFAULT_ARTIFACT,
    device: str = "cpu",
    classifier: tuple[ApparelClassifier, tuple[str, ...], int] | None = None,
) -> list[tuple[str, float]]:
    model, labels, image_size = classifier or load_classifier(artifact_path, device)
    with Image.open(image_path) as image:
        image = image.convert("RGB").resize((image_size, image_size))
        pixels = np.asarray(image, dtype=np.float32) / 255.0
    pixels = (pixels - 0.5) / 0.5
    tensor = torch.from_numpy(pixels.transpose(2, 0, 1).copy()).unsqueeze(0).to(device)
    with torch.no_grad():
        probabilities = model(tensor).softmax(dim=1)[0].tolist()
    ranked = sorted(zip(labels, probabilities, strict=True), key=lambda item: item[1], reverse=True)
    return [(label, float(score)) for label, score in ranked]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--epochs", type=int, default=20)
    args = parser.parse_args()
    count = prepare_subset(args.archive, args.data_dir)
    metrics = train_model(args.data_dir, epochs=args.epochs)
    print("Myntra Fashion Product Images | apparel category classifier")
    print(f"Subset: {count:,} real catalog images across {len(metrics['classes'])} classes")
    print(f"Validation accuracy: {metrics['accuracy']:.1%}")
    print(f"Classes: {', '.join(metrics['classes'])}")
    print("Predictions categorize catalog photos; they do not detect damage or quality.")


if __name__ == "__main__":
    main()
