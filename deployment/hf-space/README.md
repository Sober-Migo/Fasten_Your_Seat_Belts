---
title: Fasten Your Seat Belts — Product Studio
emoji: 🧭
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 4.44.0
python_version: "3.12"
app_file: app.py
startup_duration_timeout: 30m
pinned: false
---

# Fasten Your Seat Belts — Product Studio

The customer-facing experience is the custom portfolio interface served at this
Space's root URL. Gradio is used only as the Space runtime shell; the product
demos call the FastAPI endpoints directly.

The five demos use trained model artifacts and public Kaggle data. Hermes SQL
Assistant uses the CC0 Online Retail dataset (541,909 transactions); its SQLite
database is generated from the bundled archive when the Space starts.

Apparel image classification uses a short ZeroGPU task. The other FastAPI
endpoints use CPU inference. ZeroGPU availability and quotas depend on Hugging
Face's free-tier limits.

This free Space may sleep while idle. The first request after a pause can take
longer while the service resumes. Outputs are informational and should not be
used as the sole basis for business or customer decisions.
