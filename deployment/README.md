# Deployment

## Hosted product studio

- **Customer interface and API:** the existing public
  [Hugging Face Space](https://huggingface.co/spaces/Sober-Migo/fasten-your-seat-belts-ai)
  serves the custom `site/` frontend and the FastAPI product endpoints. Gradio
  is mounted only as the Space SDK runtime shell; the customer interface is not
  a Gradio UI.
- **GitHub Pages:** the current Pages site remains on its previous release.
  Changes on this branch are not published to `main` or Pages.
- **Render:** `render.yaml` remains from the earlier deployment exploration.
  No Render service was created.

The Space can sleep while idle, so its first request after a pause may take
longer. Apparel image classification uses a short ZeroGPU task; the other API
endpoints run on CPU. ZeroGPU availability and quotas depend on Hugging Face's
free-tier limits.

## Run locally

From the repository root, activate `.venv`, install `requirements.txt`, and
start the API:

```bash
PORT=7861 python app.py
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
