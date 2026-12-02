"""FastAPI inference service and static frontend for the portfolio."""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from contextlib import asynccontextmanager
from functools import cache
from importlib.machinery import ModuleSpec
from io import BytesIO
from pathlib import Path
from types import ModuleType
from typing import Any

ZERO_GPU_ENABLED = os.getenv("SPACES_ZERO_GPU") == "1"
if ZERO_GPU_ENABLED:
    import spaces

import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent
SITE_DIR = ROOT_DIR / "site"
SQL_PROJECT_DIR = ROOT_DIR / "05_applied_systems" / "01_hermes_sql_assistant"
SQL_DATABASE_PATH = SQL_PROJECT_DIR / "database" / "online_retail.sqlite"
MAX_IMAGE_BYTES = 8 * 1024 * 1024


@cache
def _load_module(name: str, relative_path: str) -> ModuleType:
    module_path = ROOT_DIR / relative_path
    spec: ModuleSpec | None = importlib.util.spec_from_file_location(name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load product module at {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@cache
def _forecast_training() -> ModuleType:
    return _load_module(
        "seatbelts_demand_training",
        "01_machine_learning/training/demand_forecasting.py",
    )


@cache
def _apparel_product() -> ModuleType:
    return _load_module("seatbelts_apparel_product", "02_deep_learning/app/logic.py")


if ZERO_GPU_ENABLED:
    _apparel_product().load_classifier(device="cuda")

    @spaces.GPU(duration=10)
    def _classify_apparel_image(image_path: str) -> tuple[str, dict[str, float]]:
        return _apparel_product().classify_apparel_labels(image_path, device="cuda")
else:

    def _classify_apparel_image(image_path: str) -> tuple[str, dict[str, float]]:
        return _apparel_product().classify_apparel_labels(image_path, device="cpu")


@cache
def _forecast_artifact() -> dict[str, Any]:
    return _forecast_training().load_artifact()


@cache
def _sql_api() -> FastAPI:
    api_dir = SQL_PROJECT_DIR / "api"
    package_name = "seatbelts_hermes_api"
    package_spec = importlib.util.spec_from_file_location(
        package_name,
        api_dir / "__init__.py",
        submodule_search_locations=[str(api_dir)],
    )
    if package_spec is None or package_spec.loader is None:
        raise ImportError(f"Unable to load SQL API package from {api_dir}")
    package = importlib.util.module_from_spec(package_spec)
    sys.modules[package_spec.name] = package
    package_spec.loader.exec_module(package)

    main_spec = importlib.util.spec_from_file_location(
        f"{package_name}.main", api_dir / "main.py"
    )
    if main_spec is None or main_spec.loader is None:
        raise ImportError(f"Unable to load SQL API from {api_dir / 'main.py'}")
    main_module = importlib.util.module_from_spec(main_spec)
    sys.modules[main_spec.name] = main_module
    main_spec.loader.exec_module(main_module)
    return main_module.app


def _ensure_sql_database() -> None:
    if SQL_DATABASE_PATH.is_file():
        return
    setup_module = _load_module(
        "seatbelts_sql_database_setup",
        "05_applied_systems/01_hermes_sql_assistant/database/setup_db.py",
    )
    setup_module.build_db(database_path=str(SQL_DATABASE_PATH))


@asynccontextmanager
async def lifespan(_: FastAPI):
    _ensure_sql_database()
    yield


app = FastAPI(
    title="Fasten Your Seat Belts API",
    version="1.0.0",
    description="Inference APIs for the five customer-facing portfolio products.",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "https://sober-migo.github.io,http://localhost:7861,http://127.0.0.1:7861",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ForecastRequest(BaseModel):
    store: int = Field(ge=1)
    horizon: int = Field(default=8, ge=1, le=12)


class ReviewRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class ProductQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@app.get("/health")
def health() -> dict[str, object]:
    return {"status": "ok", "service": "Fasten Your Seat Belts API", "products": 5}


@app.get("/api/v1/forecast/stores")
def forecast_stores() -> dict[str, list[int]]:
    artifact = _forecast_artifact()
    stores = sorted(int(value) for value in artifact["history"]["Store"].unique())
    return {"stores": stores}


@app.post("/api/v1/forecast")
def forecast(request: ForecastRequest) -> dict[str, object]:
    training = _forecast_training()
    artifact = _forecast_artifact()
    try:
        forecasts = training.forecast_store(
            artifact, request.store, request.horizon
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    store_history = (
        artifact["history"]
        .loc[artifact["history"]["Store"] == request.store]
        .sort_values("Date")
        .tail(24)
    )
    history = [
        {"date": row.Date.date().isoformat(), "sales": float(row.Weekly_Sales)}
        for row in store_history.itertuples()
    ]
    metrics = artifact["metrics"]
    return {
        "store": request.store,
        "history": history,
        "forecast": forecasts,
        "metrics": {
            "mae": float(metrics["mae"]),
            "baseline_mae": float(metrics["baseline_mae"]),
            "holdout_weeks": int(metrics["holdout_weeks"]),
            "start_date": metrics["start_date"],
            "end_date": metrics["end_date"],
        },
        "note": "Historical Walmart sales are not forecasts for a different retailer.",
    }


@app.post("/api/v1/apparel")
async def classify_apparel(
    image: UploadFile = File(...),
) -> dict[str, object]:
    if image.content_type and not image.content_type.startswith("image/"):
        raise HTTPException(status_code=415, detail="Upload an image file.")
    content = await image.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image must be 8 MB or smaller.")
    try:
        with Image.open(BytesIO(content)) as uploaded_image:
            uploaded_image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=422, detail="The uploaded image is invalid.") from exc

    with tempfile.TemporaryDirectory(prefix="seatbelts-upload-") as directory:
        image_path = Path(directory) / "product-image"
        image_path.write_bytes(content)
        _, scores = await run_in_threadpool(_classify_apparel_image, str(image_path))
    if not scores:
        raise HTTPException(status_code=422, detail="The image could not be classified.")
    predictions = [
        {"label": label, "score": float(score)} for label, score in scores.items()
    ]
    return {
        "category": predictions[0]["label"],
        "score": predictions[0]["score"],
        "predictions": predictions,
        "note": "Category suggestions only; not a quality, damage, authenticity, or safety assessment.",
    }


@app.post("/api/v1/reviews")
def analyze_review(request: ReviewRequest) -> dict[str, object]:
    if not request.text.strip():
        raise HTTPException(status_code=422, detail="Enter a customer review.")
    product = _load_module("seatbelts_review_product", "03_nlp/app/logic.py")
    return product.analyze_review(request.text)


@app.post("/api/v1/qa")
def search_product_questions(request: ProductQuestionRequest) -> dict[str, object]:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Enter a product question.")
    product = _load_module("seatbelts_product_qa", "04_generative_ai_llms/app/logic.py")
    matches = product.retrieve(question, top_k=3, mode="lexical")
    return {
        "question": question,
        "mode": "lexical",
        "matches": matches,
        "message": (
            "Historical community responses are evidence, not verified manufacturer specifications."
            if matches
            else "No sufficiently relevant answered question was found. Contact the product seller; this app will not invent an answer."
        ),
    }


app.mount("/api/v1/sql", _sql_api(), name="hermes-sql-api")

if os.getenv("SPACE_ID"):
    import gradio as gr

    with gr.Blocks(title="Fasten Your Seat Belts API") as backend_status:
        gr.Markdown(
            "The customer-facing product studio is served from this Space's "
            "custom frontend. The FastAPI endpoints power its five demos."
        )
    app = gr.mount_gradio_app(app, backend_status, path="/_backend")

app.mount("/", StaticFiles(directory=SITE_DIR, html=True), name="portfolio-frontend")


if __name__ == "__main__":
    default_port = "7860" if os.getenv("SPACE_ID") else "7861"
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", default_port)),
    )
