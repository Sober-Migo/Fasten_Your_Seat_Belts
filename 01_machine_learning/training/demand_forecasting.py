"""Train store-level weekly sales forecasts on the public Walmart dataset."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DATA = ROOT_DIR / "data" / "kaggle" / "walmart_cleaned.csv"
DEFAULT_ARTIFACT = ROOT_DIR / "01_machine_learning" / "app" / "artifacts" / "weekly_sales.joblib"
FEATURES = (
    "Store",
    "week_index",
    "week_sin",
    "week_cos",
    "IsHoliday",
    "lag_1",
    "lag_4",
    "lag_52",
    "rolling_4",
)


def load_weekly_sales(csv_path: str | Path = DEFAULT_DATA) -> pd.DataFrame:
    """Aggregate department observations into one weekly total per store."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Walmart CSV not found at {path}. Run training/download_kaggle_data.py first."
        )
    data = pd.read_csv(path)
    unnamed_columns = [
        column for column in data.columns if str(column).startswith("Unnamed:")
    ]
    if unnamed_columns:
        data = data.drop(columns=unnamed_columns)
    required = {"Store", "Date", "Weekly_Sales", "IsHoliday"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Walmart CSV is missing columns: {', '.join(sorted(missing))}")

    data = data.loc[:, ["Store", "Date", "Weekly_Sales", "IsHoliday"]].copy()
    data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    data["Weekly_Sales"] = pd.to_numeric(data["Weekly_Sales"], errors="coerce")
    data["Store"] = pd.to_numeric(data["Store"], errors="coerce")
    data["IsHoliday"] = data["IsHoliday"].astype(str).str.lower().isin(
        {"true", "1", "yes"}
    )
    data = data.dropna(subset=["Store", "Date", "Weekly_Sales"])
    if data.empty:
        raise ValueError("Walmart CSV contains no valid store-week sales records.")

    weekly = (
        data.groupby(["Store", "Date"], as_index=False)
        .agg(Weekly_Sales=("Weekly_Sales", "sum"), IsHoliday=("IsHoliday", "max"))
        .sort_values(["Store", "Date"])
        .reset_index(drop=True)
    )
    return weekly


def make_features(weekly: pd.DataFrame) -> pd.DataFrame:
    """Create lagged features without using current or future sales."""
    if weekly.empty:
        raise ValueError("At least one weekly sales observation is required.")
    result = weekly.sort_values(["Store", "Date"]).copy()
    origin = result["Date"].min()
    result["week_index"] = ((result["Date"] - origin).dt.days / 7).astype(int)
    week_number = result["Date"].dt.isocalendar().week.astype(int)
    result["week_sin"] = np.sin(2 * np.pi * week_number / 52.18)
    result["week_cos"] = np.cos(2 * np.pi * week_number / 52.18)
    grouped = result.groupby("Store", sort=False)["Weekly_Sales"]
    result["lag_1"] = grouped.shift(1)
    result["lag_4"] = grouped.shift(4)
    result["lag_52"] = grouped.shift(52)
    result["rolling_4"] = grouped.transform(
        lambda values: values.shift(1).rolling(4, min_periods=4).mean()
    )
    return result


def train_and_evaluate(
    csv_path: str | Path = DEFAULT_DATA,
    artifact_path: str | Path = DEFAULT_ARTIFACT,
) -> dict[str, Any]:
    """Evaluate chronologically, then fit a final model and save its artifact."""
    weekly = load_weekly_sales(csv_path)
    featured = make_features(weekly).dropna(subset=FEATURES).reset_index(drop=True)
    dates = sorted(featured["Date"].unique())
    if len(dates) < 10:
        raise ValueError("Need at least ten usable weeks to train and evaluate.")
    holdout_weeks = min(8, len(dates) - 1)
    test_dates = dates[-holdout_weeks:]
    split_date = test_dates[0]
    train = featured.loc[featured["Date"] < split_date]
    if train.empty:
        raise ValueError("The chronological split needs both train and test rows.")

    model = RandomForestRegressor(
        n_estimators=120,
        max_depth=14,
        min_samples_leaf=2,
        n_jobs=-1,
        random_state=42,
    )
    model.fit(train.loc[:, FEATURES], train["Weekly_Sales"])
    holdout_history = weekly.loc[weekly["Date"] < split_date].copy()
    actual_values = []
    model_values = []
    baseline_values = []
    for store in sorted(int(value) for value in weekly["Store"].unique()):
        store_history = holdout_history.loc[holdout_history["Store"] == store]
        store_actuals = weekly.loc[
            (weekly["Store"] == store) & weekly["Date"].isin(test_dates)
        ].sort_values("Date")
        forecasts = forecast_store(
            {"model": model, "history": store_history}, store, holdout_weeks
        )
        if len(forecasts) != len(store_actuals):
            raise ValueError(f"Store {store} is missing one or more holdout weeks.")
        actual_values.extend(store_actuals["Weekly_Sales"].astype(float).tolist())
        model_values.extend(row["sales"] for row in forecasts)
        baseline_values.extend(
            [float(store_history["Weekly_Sales"].iloc[-1])] * holdout_weeks
        )
    model_mae = float(mean_absolute_error(actual_values, model_values))
    baseline_mae = float(mean_absolute_error(actual_values, baseline_values))

    final_model = RandomForestRegressor(
        n_estimators=120,
        max_depth=14,
        min_samples_leaf=2,
        n_jobs=-1,
        random_state=42,
    )
    final_model.fit(featured.loc[:, FEATURES], featured["Weekly_Sales"])
    metrics = {
        "mae": model_mae,
        "baseline_mae": baseline_mae,
        "train_rows": len(train),
        "test_rows": len(actual_values),
        "holdout_weeks": holdout_weeks,
        "stores": int(weekly["Store"].nunique()),
        "start_date": weekly["Date"].min().date().isoformat(),
        "end_date": weekly["Date"].max().date().isoformat(),
    }
    destination = Path(artifact_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": final_model,
            "history": weekly,
            "metrics": metrics,
            "features": FEATURES,
        },
        destination,
        compress=3,
    )
    return metrics


def load_artifact(path: str | Path = DEFAULT_ARTIFACT) -> dict[str, Any]:
    artifact_path = Path(path)
    if not artifact_path.is_file():
        raise FileNotFoundError(
            f"Forecast model not found at {artifact_path}. "
            "Run training/demand_forecasting.py to create it."
        )
    return joblib.load(artifact_path)


def forecast_store(
    artifact: dict[str, Any], store: int, horizon: int = 8
) -> list[dict[str, Any]]:
    """Forecast one store iteratively using only its prior observed/predicted weeks."""
    if horizon < 1:
        raise ValueError("Forecast horizon must be positive.")
    history = artifact["history"]
    store_history = history.loc[history["Store"] == int(store)].sort_values("Date")
    if store_history.empty:
        raise ValueError(f"Store {store} is not present in the training data.")

    sales = store_history["Weekly_Sales"].astype(float).tolist()
    dates = store_history["Date"].tolist()
    origin = history["Date"].min()
    model = artifact["model"]
    holiday_by_week = (
        store_history.assign(week=store_history["Date"].dt.isocalendar().week.astype(int))
        .groupby("week")["IsHoliday"]
        .max()
        .to_dict()
    )
    forecasts = []
    for _ in range(horizon):
        next_date = dates[-1] + pd.Timedelta(days=7)
        week_number = int(next_date.isocalendar().week)
        row = pd.DataFrame(
            [
                {
                    "Store": int(store),
                    "week_index": int((next_date - origin).days / 7),
                    "week_sin": float(np.sin(2 * np.pi * week_number / 52.18)),
                    "week_cos": float(np.cos(2 * np.pi * week_number / 52.18)),
                    "IsHoliday": bool(holiday_by_week.get(week_number, False)),
                    "lag_1": sales[-1],
                    "lag_4": sales[-4] if len(sales) >= 4 else float(np.mean(sales)),
                    "lag_52": sales[-52] if len(sales) >= 52 else float(np.mean(sales[-4:])),
                    "rolling_4": float(np.mean(sales[-4:])),
                }
            ],
            columns=FEATURES,
        )
        prediction = max(0.0, float(model.predict(row)[0]))
        forecasts.append({"date": next_date.date().isoformat(), "sales": prediction})
        dates.append(next_date)
        sales.append(prediction)
    return forecasts


def main() -> None:
    metrics = train_and_evaluate()
    print("Walmart weekly store-sales forecasting")
    print(f"Stores: {metrics['stores']} | {metrics['start_date']} to {metrics['end_date']}")
    print(f"Chronological holdout MAE: {metrics['mae']:,.2f}")
    print(f"Previous-week baseline MAE: {metrics['baseline_mae']:,.2f}")
    print(f"Saved trained product model to {DEFAULT_ARTIFACT}")


if __name__ == "__main__":
    main()
