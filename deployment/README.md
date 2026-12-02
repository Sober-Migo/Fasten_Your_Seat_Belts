# Deployment

## Customer-facing application

- **Frontend:** [GitHub Pages](https://sober-migo.github.io/Fasten_Your_Seat_Belts/)
  is live. The workflow at `.github/workflows/deploy-portfolio.yml` publishes
  the custom `site/` frontend when changes are pushed to `main`.
- **Inference API:** `app.py` is a FastAPI service. `render.yaml` configures a
  free Render web service, but that service has not yet been created. Connect
  this repository to Render and deploy the blueprint to publish the API. No
  paid Render service is configured.
- **Local:** FastAPI also serves the static frontend, so one process runs both
  parts at `http://localhost:7861/`.

The GitHub Pages frontend uses the Render API URL in `site/config.js`. Set
`CORS_ORIGINS` on the API service to include
`https://sober-migo.github.io`. Render's free service can sleep while idle and
has limited memory and CPU; the first request may take longer after inactivity.
The lightweight product-Q&A demo uses lexical TF-IDF retrieval to fit that
resource tier. The full hybrid retrieval pipeline remains available in the
project's Python logic and tests.

## Run locally

From the repository root, activate the workspace `.venv`, install
`requirements.txt`, and start the API:

```bash
PORT=7861 python app.py
```

Open `http://localhost:7861/`. The demo SQLite database is generated
automatically if it is missing. Raw Kaggle archives are not required to run the
customer-facing applications.

## Deploy the backend

In Render, create a new Blueprint from this repository and apply `render.yaml`.
It creates a **free** Docker web service with `/health` as its health check.
After Render assigns the service URL, update `site/config.js` if the hostname
differs from `https://fasten-your-seat-belts-api.onrender.com`, then push the
change to publish the frontend.

## Data boundaries

The API ships trained product artifacts and the compact CC0 Online Retail
archive needed to build the SQL database. Other raw Kaggle downloads and the
workspace virtual environment are not included. Uploaded apparel images are
size-limited, processed in a temporary directory, and removed after inference.
