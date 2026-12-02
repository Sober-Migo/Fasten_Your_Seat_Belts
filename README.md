# Fasten Your Seat Belts

[![Project tests](https://github.com/Sober-Migo/Fasten_Your_Seat_Belts/actions/workflows/project-tests.yml/badge.svg)](https://github.com/Sober-Migo/Fasten_Your_Seat_Belts/actions/workflows/project-tests.yml)

A full-stack AI/ML engineering portfolio organized around customer-facing products. Each learning zone includes a reproducible real-data training pipeline (`training/`) and a separate inference layer (`app/`); a single FastAPI + Gradio portal at [app.py](./app.py) brings all five products together with interactive examples, visualizations, and a `/health` endpoint.

**Live portfolio:** [GitHub Pages](https://sober-migo.github.io/Fasten_Your_Seat_Belts/) · **Interactive demos:** [Hugging Face Space](https://huggingface.co/spaces/Sober-Migo/fasten-your-seat-belts-ai)

## Portfolio Matrix

| Zone | Customer Product | Real Dataset | Method | Key Engineering Highlight |
|---|---|---|---|---|
| 01 — Machine Learning | Weekly Sales Planning | Walmart Cleaned (421k rows) | Random Forest + Lag/Calendar Features | Chronological 8-week holdout + forecast trend chart |
| 02 — Deep Learning | Apparel Catalog Classifier | Fashion Product Images (Small) | Custom PyTorch CNN (BatchNorm + Cosine LR) | Balanced subset extraction & sample catalog demos |
| 03 — NLP | Customer Review Triage | Women's E-Commerce Clothing Reviews | TF-IDF + Logistic Regression | Uncertainty triage band & token-level explainability |
| 04 — GenAI / LLMs | Product Q&A Search | Amazon Cell Phones Q&A (20k index) | Hybrid Lexical + Semantic (LSA) Retrieval | Strict evidence-only threshold (no hallucination) |
| 05 — Applied Systems | Hermes SQL Assistant | Sample Enterprise SQLite DB | Read-Only NL-to-SQL & Query Validator | Blocks destructive SQL (`DROP`, `DELETE`, `UPDATE`) |

## Architecture

```text
app.py                              # Root customer-facing product portal
01_machine_learning/
  training/                         # Walmart data preparation and model training
  app/                              # Weekly sales forecast product
  tests/
02_deep_learning/
  training/                         # Real fashion-image subset and CNN training
  app/                              # Apparel catalog classification product
  tests/
03_nlp/
  training/                         # Real clothing-review sentiment training
  app/                              # Review triage product
  tests/
04_generative_ai_llms/
  training/                         # Real Amazon Q&A preparation
  app/                              # Grounded product Q&A retrieval
  tests/
05_applied_systems/
  01_hermes_sql_assistant/          # A separately numbered applied project
```

`training/` describes how each product was built. `app/` contains the logic and trained artifacts needed by its customer UI. Raw Kaggle archives and intermediate data live under Git-ignored `data/kaggle/`. The portal is **not** nested inside `05_applied_systems/`.

## Run the portal

### One workspace environment

The repository is one workspace, so its active Python projects use one root `.venv`:

```bash
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install --index-url https://download.pytorch.org/whl/cpu "torch==2.3.1+cpu"
python -m pip install -r requirements.txt
```

Trained model artifacts and the compact Q&A knowledge base are included, so the customer portal runs without downloading raw datasets. Downloading is only needed to reproduce training or rebuild the knowledge base.

## Reproduce training with the real datasets

The following commands can take time, particularly Zone 02's image archive and CNN training. Downloads remain local and are not committed.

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

Each product's exact source, license, evaluation, and limitations are in its zone README. The products use public Kaggle datasets; they do not train on generated or synthetic examples.

### Launch and test

```bash
PORT=7861 python app.py
```

Keep the foreground terminal open while testing. In VS Code, **Terminal → Run Task → Run learning portal** starts the same root app in a visible integrated terminal. Stop that task to stop the server. Tests:

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s 01_machine_learning/tests -v
python -m unittest discover -s 02_deep_learning/tests -v
python -m unittest discover -s 03_nlp/tests -v
python -m unittest discover -s 04_generative_ai_llms/tests -v
```

## Applied systems and deployment

The SQL assistant lives at [05_applied_systems/01_hermes_sql_assistant/](./05_applied_systems/01_hermes_sql_assistant/). The root [Dockerfile](./Dockerfile), [Render](./render.yaml), [Railway](./railway.json), and [Fly.io](./fly.toml) configs deploy the root portal. Review each dataset's license and each model's limitations before commercial or operational use.

## Learning sources

| Zone | Learning focus | Course repository |
|---|---|---|
| 01 — Machine Learning | ML foundations | [Coursera_Machine_Learning_Specialization](https://github.com/Sober-Migo/Coursera_Machine_Learning_Specialization) |
| 02 — Deep Learning | Neural networks and computer vision | [Coursera_Deep_Learning_Specialization](https://github.com/Sober-Migo/Coursera_Deep_Learning_Specialization) |
| 03 — NLP | Classification, sequence models, and attention | [NLP_Specialization](https://github.com/Sober-Migo/NLP_Specialization) |
| 04 — Generative AI / LLMs | Transformers, fine-tuning, and retrieval | [IBM GenAI Engineering with LLMs](https://github.com/Sober-Migo/IBM_Generative_AI_Engineering_with_LLMs_Specialization) |

## License

The repository's portfolio code is MIT-licensed. Dataset licenses and source terms remain with their respective dataset pages.
