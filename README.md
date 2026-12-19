# Fasten Your Seat Belts

[![Project tests](https://github.com/Sober-Migo/Fasten_Your_Seat_Belts/actions/workflows/project-tests.yml/badge.svg)](https://github.com/Sober-Migo/Fasten_Your_Seat_Belts/actions/workflows/project-tests.yml)

A portfolio of five customer-facing AI products built on real-world data. Each project keeps its training pipeline separate from the product application; the root repository provides one polished frontend and a FastAPI inference service.

## Full portfolio demo

![Full portfolio demo showing all five products](assets/full-demo.gif)

Explore each [product and its focused demo](#products) below.

## Where it is deployed

- **Custom product studio and inference API:** hosted in the existing free [Hugging Face Space](https://huggingface.co/spaces/Sober-Migo/fasten-your-seat-belts-ai). The customer-facing experience is custom HTML/CSS/JavaScript; Gradio is only the Space runtime shell.
- **GitHub Pages:** [the portfolio](https://sober-migo.github.io/Fasten_Your_Seat_Belts/) is published from `main` by GitHub Actions.
- **Local full experience:** the root FastAPI app serves both the frontend and product APIs at `http://localhost:7861/`.

The free Space can sleep when idle, so its first request may take longer. The frontend shows the API connection state and reports request errors rather than displaying placeholder predictions.

## Products

| # | Product | Real-world data | Method | Product focus |
|---|---|---|---|---|
| 01 | Store Sales Outlook | Walmart weekly sales · 421,570 source rows | Random Forest with calendar and lag features | Chronological holdout and store-level forecast |
| 02 | Apparel Vision | Fashion Product Images (Small) | PyTorch CNN | Six-category image classification |
| 03 | Voice of the Customer | Women's E-Commerce Clothing Reviews | TF-IDF and Logistic Regression | Review triage with uncertainty and phrase signals |
| 04 | Product Q&A Finder | Amazon Cell Phones Q&A · 20,000 indexed records | TF-IDF retrieval | Evidence-based historical answers; no generated claims |
| 05 | Hermes SQL Assistant | Kaggle Online Retail · 541,909 transactions | FastAPI and read-only SQL execution | Revenue, country, product, and monthly analysis |

## Architecture

```text
site/                               # Customer-facing HTML, CSS, JS and screenshots
app.py                              # FastAPI API and local static frontend server
01_machine_learning/
  training/                         # Walmart data preparation and model training
  app/                              # Forecast product logic and trained artifact
02_deep_learning/
  training/                         # Fashion image preparation and CNN training
  app/                              # Apparel classifier and trained artifact
03_nlp/
  training/                         # Review preprocessing and sentiment training
  app/                              # Review analysis and trained artifact
04_generative_ai_llms/
  training/                         # Amazon Q&A preparation and index generation
  app/                              # Product-question retrieval and knowledge base
05_applied_systems/
  01_hermes_sql_assistant/          # SQL API, real Kaggle data, and tests
deployment/                         # Hosting and deployment documentation
tests/                              # Root API regression tests
```

Training is part of each project; the portfolio itself stays at the repository root. Raw Kaggle downloads and intermediate files remain local under the ignored `data/kaggle/` directory. The SQL product includes a compact CC0 Kaggle source archive; trained model artifacts and the Q&A knowledge base are also included so the apps run without fetching source data.

## Run the application

The project is managed with [uv](https://docs.astral.sh/uv/) when it is available and automatically falls back to plain `pip` when it is not. Either way one workspace-level `.venv/` environment is used.

**Fastest — one command (uv preferred, pip fallback, builds the SQLite DB, launches):**

```bash
./run.sh                       # Linux/macOS (Git Bash on Windows works too)
```

Or do it step by step. **With uv** (recommended):

```bash
uv sync                        # create .venv and install from uv.lock
uv run python app.py           # start on http://localhost:7861/
```

**Without uv** (plain Python + pip, works the same):

```bash
python3.11 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
PORT=7861 python app.py
```

`requirements.txt` pins the lean web-app dependencies only (no torch — the app never imports it; it runs on CPU or GPU identically). If you don't have uv and want it: `pip install uv`.

Open [http://localhost:7861/](http://localhost:7861/). In VS Code, use **Terminal → Run Task → Run customer-facing app** to start the same service in a visible integrated terminal. Keep the terminal open while testing and stop the task to shut the service down.

The API health endpoint is `/health`; interactive API documentation is available at `/docs`. The SQL API is mounted at `/api/v1/sql`. Its SQLite database is built automatically from the bundled real transaction data.

## Tests

```bash
# with uv:
uv run python -m unittest discover -s tests -v
# or with the venv directly (uv or pip created it identically):
./.venv/bin/python -m unittest discover -s tests -v
(cd 01_machine_learning && ../.venv/bin/python -m unittest discover -s tests -v)
(cd 02_deep_learning && ../.venv/bin/python -m unittest discover -s tests -v)
(cd 03_nlp && ../.venv/bin/python -m unittest discover -s tests -v)
(cd 04_generative_ai_llms && ../.venv/bin/python -m unittest discover -s tests -v)
(cd 05_applied_systems/01_hermes_sql_assistant && ../../.venv/bin/python -m unittest discover -s tests -v)
```

## Reproduce training

Training needs the optional `gpu` extra (torch + CUDA stack), which the web app does not install by default:

```bash
uv sync --extra gpu          # or, plain pip: python -m pip install -r requirements-gpu.txt
```

These commands download public Kaggle data locally and can take time. Downloads are not committed.

```bash
python 01_machine_learning/training/download_kaggle_data.py
python 01_machine_learning/training/demand_forecasting.py

python 02_deep_learning/training/download_kaggle_data.py
python 02_deep_learning/training/product_image_triage.py

python 03_nlp/training/download_kaggle_data.py
python 03_nlp/training/review_sentiment.py

python 04_generative_ai_llms/training/download_kaggle_data.py
python 04_generative_ai_llms/training/amazon_qa.py
```

Dataset source details, licenses, evaluation, and product limitations are documented in each project README. The four learning products train or retrieve over real Kaggle data, and Hermes queries real Kaggle retail transactions; no synthetic transaction rows are used.

## Deployment and use

See [`deployment/README.md`](deployment/README.md) for the Hugging Face Space, GitHub Pages publication status, local launch instructions, and data boundaries. Read the source terms and review each model's limitations before commercial or operational use.

## Learning sources

| Project | Learning focus | Course repository |
|---|---|---|
| 01 — Machine Learning | ML foundations | [Coursera Machine Learning Specialization](https://github.com/Sober-Migo/Coursera_Machine_Learning_Specialization) |
| 02 — Deep Learning | Neural networks and computer vision | [Coursera Deep Learning Specialization](https://github.com/Sober-Migo/Coursera_Deep_Learning_Specialization) |
| 03 — NLP | Classification, sequence models, and attention | [NLP Specialization](https://github.com/Sober-Migo/NLP_Specialization) |
| 04 — Generative AI / LLMs | Transformers, fine-tuning, and retrieval | [IBM GenAI Engineering with LLMs](https://github.com/Sober-Migo/IBM_Generative_AI_Engineering_with_LLMs_Specialization) |

## License

The portfolio code is MIT-licensed. Dataset licenses and source terms remain with their respective dataset pages.
