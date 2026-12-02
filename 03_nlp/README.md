# Zone 03 — Customer Review Triage

This product estimates whether a real clothing review expresses positive or negative sentiment so staff can prioritize reading it. It does not replace the original message or make customer decisions.

![Voice of the Customer product interface](../site/assets/screenshots/03-review-insights.png)

## Project layout

```text
03_nlp/
├── training/       # Kaggle download, rating labels, evaluation, final model fit
├── app/            # Customer-facing sentiment logic and generated model artifact
└── tests/          # Rating labels and data validation tests
```

## Run from the repository root

```bash
python 03_nlp/training/download_kaggle_data.py
python 03_nlp/training/review_sentiment.py
(cd 03_nlp && python -m unittest discover -s tests -v)
PORT=7861 python app.py
```

The trained model is included at `03_nlp/app/artifacts/review_sentiment.joblib`; the root customer app can run without downloading the raw reviews. Re-running training overwrites the artifact; raw data stays in the ignored `data/kaggle/` folder.

## Data and method

- **Source:** [Women's E-Commerce Clothing Reviews](https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews), Kaggle dataset version 1.
- **License:** CC0: Public Domain (per the Kaggle dataset page).
- **Data:** real anonymized customer reviews and ratings. One- and two-star reviews are labeled negative; four- and five-star reviews positive; three-star reviews are excluded as neutral.
- **Model:** TF-IDF features with logistic regression; stratified holdout metrics include macro F1 and class-specific precision/recall.
- **Example run:** 91.8% holdout accuracy, 0.830 macro F1, and 82.9% recall on negative reviews. These scores describe this dataset split, not all customers or writing styles.
- **Use:** review each original message. Ratings and sentiment may reflect different experiences, language, and context.
