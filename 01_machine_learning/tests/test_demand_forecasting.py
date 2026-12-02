import tempfile
import unittest
from pathlib import Path

import pandas as pd
from training.demand_forecasting import (
    FEATURES,
    forecast_store,
    load_weekly_sales,
    make_features,
    train_and_evaluate,
)


class WalmartForecastTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temporary_directory.name) / "walmart.csv"
        rows = []
        for store in (1, 2):
            for week in range(80):
                for department in (1, 2):
                    rows.append(
                        {
                            "Store": store,
                            "Date": (
                                pd.Timestamp("2010-01-01")
                                + pd.Timedelta(weeks=week)
                            ).strftime("%m/%d/%Y"),
                            "IsHoliday": week % 10 == 0,
                            "Dept": department,
                            "Weekly_Sales": 100 + week + department,
                        }
                    )
        pd.DataFrame(rows).to_csv(self.csv_path, index=False)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_load_aggregates_department_rows_to_store_weeks(self):
        weekly = load_weekly_sales(self.csv_path)
        self.assertEqual(len(weekly), 160)
        self.assertEqual(weekly.iloc[0]["Weekly_Sales"], 203)

    def test_feature_lags_are_from_prior_weeks(self):
        features = make_features(load_weekly_sales(self.csv_path))
        first_complete = features.loc[features["lag_52"].notna()].iloc[0]
        self.assertEqual(first_complete["lag_1"], 305)
        self.assertEqual(first_complete["lag_52"], 203)
        self.assertIn("rolling_4", FEATURES)

    def test_training_saves_artifact_and_forecasts_requested_store(self):
        artifact_path = Path(self.temporary_directory.name) / "model.joblib"
        metrics = train_and_evaluate(self.csv_path, artifact_path)
        self.assertEqual(metrics["stores"], 2)
        self.assertTrue(artifact_path.is_file())
        from joblib import load

        forecast = forecast_store(load(artifact_path), 1, horizon=3)
        self.assertEqual(len(forecast), 3)
        self.assertGreaterEqual(forecast[0]["sales"], 0)

    def test_unknown_store_is_reported(self):
        artifact = {
            "history": load_weekly_sales(self.csv_path),
            "model": None,
        }
        with self.assertRaisesRegex(ValueError, "not present"):
            forecast_store(artifact, 99)


if __name__ == "__main__":
    unittest.main()
