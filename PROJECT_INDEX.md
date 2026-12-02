# Project Index

## Portfolio entry points

| Item | Location | Purpose |
|---|---|---|
| Customer frontend | [site/](./site/) | Five-product portfolio UI, interactive demos, and screenshots. |
| Product API | [app.py](./app.py) | FastAPI inference endpoints and local static-site server. |
| Applied systems | [05_applied_systems/](./05_applied_systems/) | Independently numbered applied products. |
| Workspace setup and architecture | [README.md](./README.md) | Environment, launch, data, and folder layout. |

## Products

Each learning product separates model/data work in `training/` from customer-facing logic and artifacts in `app/`.

| Product | Customer application | Project |
|---|---|---|
| 01 — Machine Learning | Walmart weekly store sales forecast | [Training](./01_machine_learning/training/) · [App](./01_machine_learning/app/) |
| 02 — Deep Learning | Apparel catalog image classifier | [Training](./02_deep_learning/training/) · [App](./02_deep_learning/app/) |
| 03 — NLP | Clothing review sentiment triage | [Training](./03_nlp/training/) · [App](./03_nlp/app/) |
| 04 — Generative AI / LLMs | Grounded retrieval over Amazon product Q&A | [Training](./04_generative_ai_llms/training/) · [App](./04_generative_ai_llms/app/) |
| 05 — Applied Systems | Hermes read-only SQL assistant | [Project](./05_applied_systems/01_hermes_sql_assistant/) |

All five products use real public Kaggle data. Hermes includes the compact CC0 Online Retail source archive and builds its SQLite database from those original transactions. See each project README for data provenance, licenses, evaluation, limitations, and setup instructions. Other raw downloads and intermediate training subsets remain local under the ignored `data/kaggle/` directory.
