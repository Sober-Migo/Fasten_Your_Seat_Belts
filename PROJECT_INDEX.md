# Project Index

## Portfolio entry points

| Item | Location | Purpose |
|---|---|---|
| Root customer portal | [app.py](./app.py) | Launch the four real-data products. |
| Applied systems | [05_applied_systems/](./05_applied_systems/) | Independently numbered applied projects. |
| Workspace setup and architecture | [README.md](./README.md) | Environment, launch, data, and folder layout. |

## Learning products

Each zone separates model/data work in `training/` from customer-facing logic in `app/`.

| Zone | Customer product | Training and app |
|---|---|---|
| 01 — Machine Learning | Walmart weekly store sales forecast | [training/](./01_machine_learning/training/) · [app/](./01_machine_learning/app/) |
| 02 — Deep Learning | Apparel catalog image classifier | [training/](./02_deep_learning/training/) · [app/](./02_deep_learning/app/) |
| 03 — NLP | Clothing review sentiment triage | [training/](./03_nlp/training/) · [app/](./03_nlp/app/) |
| 04 — Generative AI / LLMs | Grounded retrieval over Amazon product Q&A | [training/](./04_generative_ai_llms/training/) · [app/](./04_generative_ai_llms/app/) |

All four products use real public Kaggle data. See each zone's README for its exact source, license, model, evaluation, limitations, and setup commands. Dataset downloads and intermediate training subsets are kept out of Git in `data/kaggle/`.
