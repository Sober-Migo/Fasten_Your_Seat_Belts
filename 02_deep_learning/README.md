# Zone 02 — Apparel Catalog Classifier

This customer-facing product assigns one of six catalog categories to an uploaded apparel photo. It is not a damage, quality, or safety inspector.

![Apparel Vision product interface](../site/assets/screenshots/02-apparel-vision.png)

## Project layout

```text
02_deep_learning/
├── training/       # Kaggle download, balanced image subset, CNN training
├── app/            # Image prediction logic and generated model artifact
└── tests/          # Image loading, labels, and inference tests
```

## Run from the repository root

```bash
python 02_deep_learning/training/download_kaggle_data.py
python 02_deep_learning/training/product_image_triage.py
(cd 02_deep_learning && python -m unittest discover -s tests -v)
PORT=7861 python app.py
```

The Kaggle archive is large. Training extracts only a balanced subset to the ignored `data/kaggle/fashion-product-subset/`; the trained CPU model is included at `02_deep_learning/app/artifacts/apparel_classifier.pt`. The root customer app can run without downloading the full archive.

## Data and method

- **Source:** [Fashion Product Images (Small)](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-small), Kaggle dataset version 1.
- **License:** MIT (per the Kaggle dataset page).
- **Data:** real catalog images and article-type labels; the default run uses up to 180 photos from each of six categories.
- **Model:** a 4-block PyTorch CNN with BatchNorm, Dropout, and CosineAnnealingLR trained for 15 epochs, with a held-out validation split. The current balanced-sample run reached **87.0%** validation accuracy (up from a 54.6% 3-layer baseline); verify the predicted category manually.
- **Use:** predictions are category suggestions. Confirm catalog labels before publishing; do not use the model to reject or assess products.
