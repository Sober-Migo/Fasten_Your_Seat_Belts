# Fasten Your Seat Belts — production image.
#
# Depends on uv (installed below) but stays pip-tolerant: if uv is unavailable
# at build time it falls back to `pip install -r requirements.txt`. The file
# torch==2.3.1 is the default CUDA-enabled PyPI wheel, so both paths
# install the identical GPU wheel the local venv uses.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=7860

WORKDIR /app

# libgomp1 is required by the torch wheel at runtime.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Bring in uv; fall back to pip if the uv package is somehow unavailable.
RUN pip install --no-cache-dir uv || true

# Install torch (CUDA) and the rest from requirements.txt; uv and pip
# both read the same pins so the image and the local venv match.
COPY pyproject.toml uv.lock requirements.txt ./
RUN if command -v uv >/dev/null 2>&1; then \
        uv pip install --system --quiet -r requirements.txt; \
    else \
        pip install --no-cache-dir -r requirements.txt; \
    fi

COPY . .
RUN python 05_applied_systems/01_hermes_sql_assistant/database/setup_db.py

EXPOSE 7860
CMD ["python", "app.py"]
