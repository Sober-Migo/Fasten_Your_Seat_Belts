from io import BytesIO
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient
from PIL import Image

import app


class ProductApiTests(unittest.TestCase):
    def setUp(self):
        self.client_context = TestClient(app.app)
        self.client = self.client_context.__enter__()

    def tearDown(self):
        self.client_context.__exit__(None, None, None)

    def test_root_serves_the_custom_product_studio(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Product studio", response.text)

        script = self.client.get("/script.js")
        self.assertEqual(script.status_code, 200)
        self.assertIn("apiBaseUrl", self.client.get("/config.js").text)

    def test_health_and_cors(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["products"], 5)

        preflight = self.client.options(
            "/health",
            headers={
                "Origin": "https://sober-migo.github.io",
                "Access-Control-Request-Method": "GET",
            },
        )
        self.assertEqual(preflight.status_code, 200)
        self.assertEqual(
            preflight.headers["access-control-allow-origin"],
            "https://sober-migo.github.io",
        )

    def test_forecast_validation_does_not_load_model(self):
        with patch.object(app, "_forecast_artifact") as load_artifact:
            response = self.client.post("/api/v1/forecast", json={"horizon": 4})
        self.assertEqual(response.status_code, 422)
        load_artifact.assert_not_called()

    def test_forecast_returns_history_metrics_and_requested_horizon(self):
        history = pd.DataFrame(
            {
                "Store": [1],
                "Date": pd.to_datetime(["2012-01-01"]),
                "Weekly_Sales": [100.0],
                "IsHoliday": [False],
            }
        )
        artifact = {
            "history": history,
            "metrics": {
                "mae": 12.5,
                "baseline_mae": 20.0,
                "holdout_weeks": 2,
                "start_date": "2012-01-01",
                "end_date": "2012-01-08",
            },
        }
        training = SimpleNamespace(
            forecast_store=lambda _artifact, _store, horizon: [
                {"date": f"2012-01-{14 + 7 * index:02}", "sales": 120.0 + index}
                for index in range(horizon)
            ]
        )
        with (
            patch.object(app, "_forecast_artifact", return_value=artifact),
            patch.object(app, "_forecast_training", return_value=training),
        ):
            response = self.client.post(
                "/api/v1/forecast", json={"store": 1, "horizon": 2}
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["store"], 1)
        self.assertEqual(len(payload["forecast"]), 2)
        self.assertEqual(payload["history"][0]["sales"], 100.0)
        self.assertEqual(payload["metrics"]["mae"], 12.5)

    def test_review_and_qa_endpoints_return_structured_product_results(self):
        review_product = SimpleNamespace(
            analyze_review=lambda text: {
                "sentiment": "positive",
                "score": 0.9,
                "text_length": len(text),
            }
        )
        with patch.object(app, "_load_module", return_value=review_product):
            review = self.client.post(
                "/api/v1/reviews", json={"text": "Great fit and fabric."}
            )
        self.assertEqual(review.status_code, 200)
        self.assertEqual(review.json()["sentiment"], "positive")

        qa_product = SimpleNamespace(
            retrieve=lambda question, top_k, mode: [
                {
                    "asin": "demo-1",
                    "question": question,
                    "answer": "Historical answer.",
                    "similarity": 0.42,
                }
            ]
        )
        with patch.object(app, "_load_module", return_value=qa_product) as loader:
            qa = self.client.post(
                "/api/v1/qa", json={"question": "Can this be washed?"}
            )
        self.assertEqual(qa.status_code, 200)
        self.assertEqual(qa.json()["mode"], "lexical")
        self.assertEqual(qa.json()["matches"][0]["asin"], "demo-1")
        self.assertEqual(loader.call_args.args[0], "seatbelts_product_qa")

    def test_apparel_rejects_non_image_uploads(self):
        response = self.client.post(
            "/api/v1/apparel",
            files={"image": ("notes.txt", b"not an image", "text/plain")},
        )
        self.assertEqual(response.status_code, 415)

    def test_apparel_api_classifies_a_valid_image_on_cpu(self):
        image_file = BytesIO()
        Image.new("RGB", (4, 4), (30, 120, 200)).save(image_file, format="PNG")
        image_bytes = image_file.getvalue()

        def classify(image_path, device):
            self.assertTrue(Path(image_path).is_file())
            self.assertEqual(Path(image_path).read_bytes(), image_bytes)
            self.assertEqual(device, "cpu")
            return "Category suggestion.", {"Tshirts": 0.9, "Shirts": 0.1}

        product = SimpleNamespace(classify_apparel_labels=classify)
        with patch.object(app, "_apparel_product", return_value=product):
            response = self.client.post(
                "/api/v1/apparel",
                files={"image": ("catalog.png", image_bytes, "image/png")},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["category"], "Tshirts")
        self.assertEqual(len(response.json()["predictions"]), 2)

    def test_sql_api_is_mounted(self):
        response = self.client.get("/api/v1/sql/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

        analysis = self.client.post(
            "/api/v1/sql/analyze",
            json={"question": "What was the total revenue?"},
        )
        self.assertEqual(analysis.status_code, 200)
        payload = analysis.json()
        self.assertEqual(payload["columns"], ["revenue_gbp", "invoice_count"])
        self.assertEqual(payload["rows"][0], [10_666_684.54, 19_960])

        countries = self.client.post(
            "/api/v1/sql/analyze",
            json={"question": "Which countries had the highest revenue?"},
        )
        self.assertEqual(countries.status_code, 200)
        self.assertEqual(countries.json()["rows"][0][0], "United Kingdom")

        rejected = self.client.post(
            "/api/v1/sql/analyze",
            json={"query": "CREATE TABLE unexpected (id INTEGER)"},
        )
        self.assertEqual(rejected.status_code, 400)

        top_products = self.client.post(
            "/api/v1/sql/analyze",
            json={"question": "What are the top selling products?"},
        )
        self.assertEqual(top_products.status_code, 200)
        self.assertEqual(len(top_products.json()["rows"]), 10)


if __name__ == "__main__":
    unittest.main()
