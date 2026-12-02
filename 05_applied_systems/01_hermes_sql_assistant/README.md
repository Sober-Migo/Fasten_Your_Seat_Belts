# 01 — Hermes SQL Assistant

This applied project has a standalone Gradio interface and a read-only FastAPI service.

## Structure

```text
01_hermes_sql_assistant/
├── app/          # Standalone Gradio UI
├── api/          # FastAPI service and read-only query executor
├── database/     # Sample database generator
├── skills/       # Hermes SQL analysis skill
└── tests/        # API/query regression tests
```

The bundled sample schema and records are fixtures for the SQL safety demo, not a real customer database.

## Run locally

Use the repository's [workspace environment](../../../README.md#run-the-portal), then from this project directory:

```bash
python database/setup_db.py

# Gradio UI
python app/gradio_ui.py

# FastAPI service (in another terminal)
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

The API health check is `GET /health`. `POST /analyze` accepts a supported question or a read-only `SELECT` query.

## Tests

From this directory:

```bash
python tests/test_queries.py
```

## Docker

```bash
docker compose up --build
```

This starts the FastAPI service on port 8000. To build the separate Gradio image instead:

```bash
docker build -f Dockerfile-gradio -t hermes-sql-ui .
docker run --rm -p 7860:7860 hermes-sql-ui
```
