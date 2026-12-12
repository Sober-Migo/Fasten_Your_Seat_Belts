# Deployment

## Hosted product studio

- **Customer interface and API:** the existing public
  [Hugging Face Space](https://huggingface.co/spaces/Sober-Migo/fasten-your-seat-belts-ai)
  serves the custom `site/` frontend and the FastAPI product endpoints. Gradio
  is mounted only as the Space SDK runtime shell; the customer interface is not
  a Gradio UI.
- **GitHub Pages:** the portfolio is published from `main` by the
  `deploy-portfolio.yml` GitHub Actions workflow.
- **Render:** `render.yaml` remains from the earlier deployment exploration.
  No Render service was created.

The Space can sleep while idle, so its first request after a pause may take
longer. All product requests, including the compact apparel classifier, run on
CPU so public demos do not depend on visitor ZeroGPU quotas. The Space retains
its free ZeroGPU runtime, but inference does not request GPU allocations.

## Run locally

From the repository root, `./run.sh` creates the environment with uv when
available (falling back to plain `pip` otherwise), builds the database, and
starts the app. Or manually:

```bash
uv sync            # or: python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
PORT=7861 .venv/bin/python app.py
```

Open `http://localhost:7861/`. The Online Retail SQLite database is generated
automatically from the bundled CC0 Kaggle archive if it is missing.

## Hugging Face Space files

The Space uses the Gradio SDK on Python 3.12. Its Space-specific dependency list
is in [`hf-space/requirements.txt`](hf-space/requirements.txt); it intentionally
does not pin Torch, because the ZeroGPU runtime supplies a compatible build.
The Space card template is [`hf-space/README.md`](hf-space/README.md).

When updating the Space, publish the current API, static frontend, product
inference modules/artifacts, SQL API, and Online Retail archive. Do not upload
the local virtual environment, raw training datasets, or credentials.

## Data boundaries

The API ships trained product artifacts and the compact CC0 Online Retail
archive needed to build the SQL database. Other raw Kaggle downloads and the
workspace virtual environment are not included. Uploaded apparel images are
size-limited, processed in a temporary directory, and removed after inference.
