"""Root customer-product portal for the Fasten Your Seat Belts portfolio."""

from __future__ import annotations

import importlib.util
import os
import sys
from functools import cache
from pathlib import Path

if os.getenv("SPACES_ZERO_GPU") == "1":
    import spaces

import gradio as gr
import uvicorn
from fastapi import FastAPI

ROOT_DIR = Path(__file__).resolve().parent


@cache
def _load_product(name: str, relative_path: str):
    module_path = ROOT_DIR / relative_path
    spec = importlib.util.spec_from_file_location(f"seatbelts_product_{name}", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load product module at {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


demand_product = _load_product(
    "demand_forecasting", "01_machine_learning/app/logic.py"
)
image_product = _load_product("apparel_classifier", "02_deep_learning/app/logic.py")
review_product = _load_product("review_sentiment", "03_nlp/app/logic.py")
qa_product = _load_product("product_qa", "04_generative_ai_llms/app/logic.py")
sql_product = _load_product(
    "hermes_sql", "05_applied_systems/01_hermes_sql_assistant/app/gradio_ui.py"
)

if os.getenv("SPACES_ZERO_GPU") == "1":

    @spaces.GPU(duration=10)
    def _classify_apparel_labels(image_path: str | None):
        """Classify a catalog photo with the ZeroGPU-backed apparel model."""
        return image_product.classify_apparel_labels(image_path, device="cuda")

else:

    def _classify_apparel_labels(image_path: str | None):
        return image_product.classify_apparel_labels(image_path)

_STORE_CHOICES = demand_product.available_stores()
_APPAREL_EXAMPLES_DIR = ROOT_DIR / "02_deep_learning" / "app" / "examples"
_APPAREL_EXAMPLES = [
    [str(path)]
    for path in sorted(_APPAREL_EXAMPLES_DIR.glob("*.jpg"))
]


def _search_qa(question: str, mode: str) -> tuple[str, list[list[object]]]:
    return qa_product.answer_product_question(question, mode=mode)


def _run_sql_assistant(query_or_question: str) -> str:
    text = (query_or_question or "").strip()
    if not text:
        return "Please enter a question or a read-only `SELECT` query."
    upper = text.upper()
    if upper.startswith("SELECT") or any(
        word in upper.split()
        for word in ("DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "PRAGMA")
    ):
        _, _, table_md = sql_product.execute_query(text)
        if table_md.startswith("⚠️"):
            return table_md
        return f"**Executed Query:**\n```sql\n{text}\n```\n\n{table_md or '*No rows returned.*'}"
    return sql_product.answer_question(text)


with gr.Blocks(
    title="Fasten Your Seat Belts — Product Portfolio",
    theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="emerald"),
) as demo:
    gr.Markdown(
        """
# Fasten Your Seat Belts
### Real-data AI/ML products built across five end-to-end engineering zones

Each product below separates **training & evaluation** (`training/`) from **customer-facing inference** (`app/`),
and ships with unit tests, reproducible Kaggle pipelines, and deployment configs.
"""
    )

    with gr.Tab("00 · Portfolio Overview"):
        gr.Markdown(
            """
### What this portfolio demonstrates

| Zone | Product | Real Dataset | Core Method | Key Engineering Highlight |
|---|---|---|---|---|
| **01 · Machine Learning** | Weekly Sales Planning | Walmart Cleaned (421k rows) | Random Forest + Lag/Calendar Features | Chronological 8-week holdout vs. naive baseline |
| **02 · Deep Learning** | Apparel Catalog Classifier | Fashion Product Images (Small) | Custom PyTorch CNN (BatchNorm + Cosine LR) | Balanced subset extraction & CPU inference |
| **03 · NLP** | Customer Review Triage | Women's E-Commerce Clothing Reviews | TF-IDF + Logistic Regression | Uncertainty triage band & token-level explainability |
| **04 · GenAI / LLMs** | Product Q&A Search | Amazon Cell Phones Q&A (20k index) | Hybrid Lexical + Semantic (LSA) Retrieval | Strict evidence-only threshold (no hallucination) |
| **05 · Applied Systems** | Hermes SQL Assistant | Sample Enterprise SQLite DB | Read-Only NL-to-SQL & Query Validator | Blocks destructive SQL (`DROP`, `DELETE`, `UPDATE`) |

### Architecture & Production Readiness
- **Clean separation:** `training/` scripts are isolated from `app/` inference modules and bundled artifacts.
- **Health monitoring:** Exposed via FastAPI at `GET /health` alongside this Gradio portal.
- **Automated testing:** Verified across 5 `unittest` suites and SQL safety regression tests in GitHub Actions.
- **Try it now:** Click any tab above and use the **Examples** at the bottom of each tab for one-click demos.
"""
        )

    with gr.Tab("01 · Weekly sales planning"):
        gr.Markdown(
            "Forecast weekly sales for a selected Walmart store using real "
            "[Walmart store-sales data](https://www.kaggle.com/datasets/ujjwalchowdhury/walmartcleaned). "
            "This historical retailer's results are not a forecast for another business."
        )
        with gr.Row():
            store_id = gr.Dropdown(
                choices=_STORE_CHOICES,
                value=_STORE_CHOICES[0] if _STORE_CHOICES else 1,
                label="Walmart store ID",
            )
            horizon = gr.Slider(
                label="Weeks ahead", minimum=1, maximum=12, value=8, step=1
            )
        forecast_button = gr.Button("Forecast weekly sales", variant="primary")
        forecast_summary = gr.Markdown()
        forecast_chart = gr.Plot(label="Historical vs. Forecasted Weekly Sales")
        forecast_table = gr.Dataframe(
            headers=["Week starting", "Predicted weekly sales value"],
            label="Store forecast",
            interactive=False,
        )
        gr.Examples(
            examples=[[1, 8], [4, 12], [20, 6]],
            inputs=[store_id, horizon],
            label="Quick store presets",
        )
        forecast_button.click(
            demand_product.forecast_with_chart,
            inputs=[store_id, horizon],
            outputs=[forecast_summary, forecast_table, forecast_chart],
        )

    with gr.Tab("02 · Apparel catalog classifier"):
        gr.Markdown(
            "Classify a catalog photo into one of six apparel categories using "
            "real product images from the MIT-licensed "
            "[Fashion Product Images (Small) dataset](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-small). "
            "This is category tagging—not damage or quality inspection."
        )
        with gr.Row():
            apparel_image = gr.Image(label="Product photo", type="filepath")
            image_predictions = gr.Label(
                num_top_classes=6, label="Category probabilities"
            )
        classify_image_button = gr.Button("Classify product", variant="primary")
        image_summary = gr.Markdown()
        if _APPAREL_EXAMPLES:
            gr.Examples(
                examples=_APPAREL_EXAMPLES,
                inputs=[apparel_image],
                label="Sample catalog photos (click to load)",
            )
        classify_image_button.click(
            _classify_apparel_labels,
            inputs=apparel_image,
            outputs=[image_summary, image_predictions],
        )

    with gr.Tab("03 · Customer review triage"):
        gr.Markdown(
            "Estimate positive or negative sentiment from real, anonymized "
            "[Women's E-Commerce Clothing Reviews](https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews). "
            "Neutral three-star reviews are excluded from training; low-confidence predictions are flagged for manual review."
        )
        review_text = gr.Textbox(
            label="Customer review", lines=4, placeholder="Paste a customer review..."
        )
        classify_review_button = gr.Button("Analyze review", variant="primary")
        review_result = gr.Markdown()
        gr.Examples(
            examples=[
                ["Absolutely love this dress! The fabric is soft, flattering, and fits true to size."],
                ["Terrible stitching and cheap material. Returned it immediately because it shrank after one wash."],
                ["The color is pretty and shipping was fast, though the sleeves feel slightly tight around the shoulders."],
            ],
            inputs=[review_text],
            label="Sample customer reviews",
        )
        classify_review_button.click(
            review_product.classify_review,
            inputs=review_text,
            outputs=review_result,
        )
        review_text.submit(
            review_product.classify_review,
            inputs=review_text,
            outputs=review_result,
        )

    with gr.Tab("04 · Product Q&A search"):
        gr.Markdown(
            "Retrieve similar answered questions from real Amazon product Q&A "
            "records using **Hybrid Lexical + Semantic (LSA)** or pure **Lexical TF-IDF** search. "
            "The app returns only historical community evidence and refuses to invent answers."
        )
        with gr.Row():
            product_question = gr.Textbox(
                label="Product question",
                lines=2,
                placeholder="Does this phone support a micro SIM card?",
                scale=3,
            )
            search_mode = gr.Radio(
                choices=["hybrid", "lexical"],
                value="hybrid",
                label="Retrieval mode",
                scale=1,
            )
        search_question_button = gr.Button("Search answered questions", variant="primary")
        qa_summary = gr.Markdown()
        qa_results = gr.Dataframe(
            headers=["ASIN", "Original question", "Original answer", "Similarity"],
            label="Retrieved Q&A evidence",
            interactive=False,
            wrap=True,
        )
        gr.Examples(
            examples=[
                ["Does this phone support a micro SIM card?", "hybrid"],
                ["Will this charger work in Europe with 220v?", "hybrid"],
                ["What is the warranty in Antarctica?", "hybrid"],
            ],
            inputs=[product_question, search_mode],
            label="Sample product questions",
        )
        search_question_button.click(
            _search_qa,
            inputs=[product_question, search_mode],
            outputs=[qa_summary, qa_results],
        )
        product_question.submit(
            _search_qa,
            inputs=[product_question, search_mode],
            outputs=[qa_summary, qa_results],
        )

    with gr.Tab("05 · Hermes SQL Assistant"):
        gr.Markdown(
            "Ask plain-English questions or run read-only `SELECT` queries against the sample enterprise database "
            "(`customers(customer_id, name, country)` · `orders(order_id, customer_id, amount, order_date)`). "
            "Destructive SQL operations (`DROP`, `DELETE`, `UPDATE`, `INSERT`) are blocked."
        )
        sql_input = gr.Textbox(
            label="Natural language question or read-only SELECT query",
            lines=2,
            placeholder="Show sales by customer",
        )
        sql_button = gr.Button("Run SQL Assistant", variant="primary")
        sql_output = gr.Markdown()
        gr.Examples(
            examples=[
                ["Show sales by customer"],
                ["What were the total sales?"],
                ["SELECT country, COUNT(*) AS customers FROM customers GROUP BY country"],
                ["DROP TABLE orders"],
            ],
            inputs=[sql_input],
            label="Sample queries & safety guardrails",
        )
        sql_button.click(
            _run_sql_assistant,
            inputs=sql_input,
            outputs=sql_output,
        )
        sql_input.submit(
            _run_sql_assistant,
            inputs=sql_input,
            outputs=sql_output,
        )

    gr.Markdown(
        "Training datasets are public Kaggle resources. Review each zone's README "
        "for dataset provenance, license, model limitations, and reproducible commands."
    )

demo.queue(default_concurrency_limit=2)

fastapi_app = FastAPI(title="Fasten Your Seat Belts — Product Portfolio")


@fastapi_app.get("/health")
def health_check() -> dict[str, object]:
    return {"status": "ok", "products": 5}


fastapi_app = gr.mount_gradio_app(fastapi_app, demo, path="/")

if __name__ == "__main__":
    port = int(os.getenv("PORT", "7860"))
    if os.getenv("SPACE_ID"):
        demo.launch(server_name="0.0.0.0", server_port=port)
    else:
        uvicorn.run(fastapi_app, host="0.0.0.0", port=port)
