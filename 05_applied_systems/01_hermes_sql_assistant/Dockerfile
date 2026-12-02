# SQL Assistant — FastAPI + Docker

FROM python:3.12-slim

WORKDIR /app

COPY requirements-api.txt /tmp/requirements.txt

RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY api /app/api
COPY database /app/database
COPY skills /app/skills

EXPOSE 8000

CMD ["sh", "-c", "python /app/database/setup_db.py && uvicorn api.main:app --host 0.0.0.0 --port 8000"]
