# 01 — Hermes SQL Assistant

Explore real retail transactions through a customer-facing SQL analytics product. Hermes accepts a small set of business questions, runs read-only queries against the full dataset, and shows the SQL and returned rows.

## Live product demo

![Hermes SQL Assistant business analytics demo](assets/demo.gif)

## Dataset

- **Source:** [Online Retail](https://www.kaggle.com/datasets/tunguz/online-retail), Kaggle version 1.
- **License:** CC0: Public Domain (per Kaggle dataset metadata).
- **Data:** 541,909 actual transactions from a UK-based online retailer, covering December 2010 through December 2011.
- **Currency:** Unit prices and calculated revenue are in the source dataset's GBP values.
- **Included source:** `database/online-retail.zip` is the compact 7.2 MB source archive. The generated SQLite database is built locally and is not committed.

The dataset includes invoice and product codes, descriptions, quantities, timestamps, unit prices, anonymous customer IDs, and countries. Cancellations, returns, and non-positive prices remain in the database; the example sales analyses explicitly exclude them. This historical data is not a statement about current market conditions.

## Structure

```text
01_hermes_sql_assistant/
├── api/          # FastAPI service and read-only query executor
├── database/     # Kaggle archive, downloader, and SQLite builder
├── skills/       # Hermes SQL analysis skill
└── tests/        # Dataset and query regression tests
```

## Run the integrated application

From the repository root, activate the workspace `.venv` and run:

```bash
PORT=7861 python app.py
```

Open [http://localhost:7861/](http://localhost:7861/) and choose **Hermes SQL
Assistant**. The app builds `database/online_retail.sqlite` from the bundled
Kaggle archive automatically if the database is missing.

## API

The standalone API can also be run from this directory:

```bash
python database/setup_db.py
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

- `GET /health`
- `POST /analyze` with a supported question or a read-only `SELECT` query

Try questions about total revenue, revenue by country, top-selling products,
or monthly revenue. SQL modifications are rejected. The integrated portfolio
mounts this API under `/api/v1/sql`.

To refresh the bundled source archive and rebuild the database:

```bash
python database/download_dataset.py
python database/setup_db.py
```

## Tests and Docker

From this directory:

```bash
python -m unittest discover -s tests -v
docker build -t hermes-sql-api .
docker run --rm -p 8000:8000 hermes-sql-api
```

The integrated application uses the root [`Dockerfile`](../../../Dockerfile)
and deploys this API alongside the other four products.
