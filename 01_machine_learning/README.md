# Zone 01 — Weekly Store Sales Planning

This zone turns the ML learning path into a customer-facing forecasting product. The app forecasts historical **Walmart** weekly sales by store; it does not claim to represent Summit Trail Outfitters or any other retailer.

![Store Sales Outlook product interface](../site/assets/screenshots/01-sales-forecast.png)

## Project layout

```text
01_machine_learning/
├── training/       # Kaggle download, feature engineering, evaluation, model fit
├── app/            # Customer-facing forecast logic and generated model artifact
└── tests/          # Focused data and forecasting tests
```

## Run from the repository root

```bash
python 01_machine_learning/training/download_kaggle_data.py
python 01_machine_learning/training/demand_forecasting.py
(cd 01_machine_learning && python -m unittest discover -s tests -v)
PORT=7861 python app.py
```

The root portal is at [app.py](../app.py). The trained model is included at `01_machine_learning/app/artifacts/weekly_sales.joblib`, so the customer app does not need the raw download. Re-running training writes the updated model there; downloaded source data remains under the ignored `data/kaggle/` directory.

## Data and method

- **Source:** [Walmart Cleaned Data](https://www.kaggle.com/datasets/ujjwalchowdhury/walmartcleaned), Kaggle dataset version 1.
- **License:** CC0: Public Domain (per the Kaggle dataset page).
- **Data:** 421,570 department/store/week rows. Department rows are aggregated into store-week sales totals before modeling.
- **Model:** Random forest with calendar, holiday, and lagged-sales features; an 8-week recursive holdout compared with a last-observed-value baseline.
- **Example run:** 8-week holdout MAE **39,468.59** versus **68,165.85** for the last-value baseline, in the dataset's sales-value measure. This is one historical split, not a future-performance guarantee.
- **Use:** a planning signal only. Check the per-store holdout metrics, recent operational changes, and inventory context before acting.
