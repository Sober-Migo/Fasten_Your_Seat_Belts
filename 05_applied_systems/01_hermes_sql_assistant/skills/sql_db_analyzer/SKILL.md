---
name: sql-db-analyzer
description: Inspects the real Online Retail transaction schema, validates read-only SQL, and summarizes revenue and product analyses.
---

# SQL Database Analyzer Skill

## Overview

Analyze the Kaggle Online Retail transaction dataset using SQLite. The service
supports read-only queries and returns the schema, executed SQL, columns, and
rows so results can be inspected.

## Rules

1. Inspect the database schema before writing a query.
2. Execute only read-only `SELECT` queries.
3. Use the actual columns and tables in the inspected schema.
4. For sales analyses, exclude cancellations and non-positive sale lines with
   `invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0`.
5. Revenue uses the source dataset's GBP values. Results describe 2010–2011
   transactions, not current market conditions.

## Execution steps

### 1. Inspect the schema

For the integrated app, check the mounted service and database schema:

```bash
curl -s http://localhost:7861/api/v1/sql/health
python -c "import sqlite3; conn=sqlite3.connect('database/online_retail.sqlite'); print(conn.execute(\"SELECT sql FROM sqlite_master WHERE type='table';\").fetchall()); conn.close()"
```

### 2. Build and validate the query

Confirm all table and column names against the inspected schema. For example,
to compare revenue by country:

```sql
SELECT country, ROUND(SUM(quantity * unit_price), 2) AS revenue_gbp
FROM transactions
WHERE invoice_no NOT LIKE 'C%' AND quantity > 0 AND unit_price > 0
GROUP BY country
ORDER BY revenue_gbp DESC
LIMIT 10;
```

Never use data-changing statements or invent values absent from the source.

### 3. Execute

Send a validated query to the mounted SQL API:

```bash
curl -s -X POST http://localhost:7861/api/v1/sql/analyze \
  -H "Content-Type: application/json" \
  -d '{"query":"SELECT country, COUNT(*) AS transactions FROM transactions GROUP BY country ORDER BY transactions DESC LIMIT 10"}' \
  | python -m json.tool
```

The response contains `tables`, `query`, `columns`, `rows`, and `message`.

### 4. Summarize

Present the returned rows clearly, state that monetary values are GBP, and
include the historical period and exclusions when discussing sales totals.
Do not treat this dataset as current or representative of every retailer.

## Folder convention

- `database/online-retail.zip` — CC0 Kaggle source archive.
- `database/online_retail.sqlite` — generated local database.
- `tests/test_queries.py` — dataset and read-only query regression tests.
