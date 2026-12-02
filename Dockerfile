FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=7860

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake libgomp1 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple "torch==2.3.1+cpu" && pip install --no-cache-dir -r requirements.txt

COPY . .
RUN python 05_applied_systems/01_hermes_sql_assistant/database/setup_db.py

EXPOSE 7860
CMD ["python", "app.py"]
