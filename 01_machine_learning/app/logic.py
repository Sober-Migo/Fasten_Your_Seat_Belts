"""Customer-facing weekly store-sales forecasting functions."""

from __future__ import annotations

import importlib.util
import sys
from functools import cache
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parents[1]
TRAINING_PATH = PROJECT_DIR / "training" / "demand_forecasting.py"


@cache
def _training():
    spec = importlib.util.spec_from_file_location(
        "walmart_demand_training", TRAINING_PATH
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load training module at {TRAINING_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@cache
def _artifact() -> dict[str, Any]:
    return _training().load_artifact()


def available_stores() -> list[int]:
    artifact = _artifact()
    return sorted(int(store) for store in artifact["history"]["Store"].unique())


def _build_forecast_figure(
    store_history: Any, forecasts: list[dict[str, Any]], store: int
) -> Any:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    recent = store_history.sort_values("Date").tail(20)
    hist_dates = pd.to_datetime(recent["Date"]).tolist()
    hist_sales = recent["Weekly_Sales"].astype(float).tolist()

    fc_dates = pd.to_datetime([row["date"] for row in forecasts]).tolist()
    fc_sales = [float(row["sales"]) for row in forecasts]

    fig, ax = plt.subplots(figsize=(8.5, 3.8), dpi=110)
    ax.plot(hist_dates, hist_sales, marker="o", linewidth=2, color="#4f46e5", label="Historical (last 20 wks)")
    if hist_dates and fc_dates:
        ax.plot(
            [hist_dates[-1]] + fc_dates,
            [hist_sales[-1]] + fc_sales,
            marker="o",
            linestyle="--",
            linewidth=2,
            color="#10b981",
            label="Forecast",
        )
        ax.axvline(hist_dates[-1], color="#9ca3af", linestyle=":", linewidth=1.2)
    ax.set_title(f"Store {int(store)} — Weekly Sales Trend & Forecast", fontsize=11, fontweight="bold")
    ax.set_ylabel("Weekly Sales Value")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", frameon=True)
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


def forecast_for_store(store: int, horizon: int = 8) -> tuple[str, list[list[object]]]:
    if store is None:
        return "Please select a Walmart store ID.", []
    training = _training()
    artifact = _artifact()
    try:
        forecasts = training.forecast_store(artifact, int(store), int(horizon))
    except ValueError as exc:
        return f"### Invalid request\n{exc}", []
    metrics = artifact["metrics"]
    summary = (
        f"### Store {int(store)} forecast\n"
        f"- {metrics['holdout_weeks']}-week holdout MAE: **{metrics['mae']:,.2f} sales-value units per store-week**\n"
        f"- Last-value baseline MAE: **{metrics['baseline_mae']:,.2f} sales-value units per store-week**\n"
        f"- Training history: {metrics['start_date']} to {metrics['end_date']}\n\n"
        "Historical Walmart sales are not forecasts for a different retailer. "
        "Use this as decision support and validate against current operations."
    )
    rows = [[row["date"], round(row["sales"], 2)] for row in forecasts]
    return summary, rows


def forecast_with_chart(
    store: int, horizon: int = 8
) -> tuple[str, list[list[object]], Any]:
    summary, rows = forecast_for_store(store, horizon)
    if not rows:
        return summary, rows, None
    artifact = _artifact()
    history = artifact["history"]
    store_history = history.loc[history["Store"] == int(store)]
    forecasts = [{"date": row[0], "sales": row[1]} for row in rows]
    fig = _build_forecast_figure(store_history, forecasts, int(store))
    return summary, rows, fig


def model_status() -> str:
    if not _training().DEFAULT_ARTIFACT.is_file():
        return "Model artifact is missing. Run the training command in this zone's README."
    return "Trained on the real Walmart public dataset."
