import unittest

from fastapi.testclient import TestClient

import app


class ProductPortalTests(unittest.TestCase):
    def test_root_portal_exposes_overview_and_five_products(self):
        labels = [
            component["props"].get("label")
            for component in app.demo.config["components"]
            if component["type"] == "tabitem"
        ]
        self.assertEqual(
            labels,
            [
                "00 · Portfolio Overview",
                "01 · Weekly sales planning",
                "02 · Apparel catalog classifier",
                "03 · Customer review triage",
                "04 · Product Q&A search",
                "05 · Hermes SQL Assistant",
            ],
        )

    def test_product_logic_modules_load_without_starting_training(self):
        self.assertTrue(callable(app.demand_product.forecast_for_store))
        self.assertTrue(callable(app.demand_product.forecast_with_chart))
        self.assertTrue(callable(app.image_product.classify_apparel))
        self.assertTrue(callable(app.image_product.classify_apparel_labels))
        self.assertTrue(callable(app.review_product.classify_review))
        self.assertTrue(callable(app.qa_product.answer_product_question))
        self.assertTrue(callable(app.sql_product.answer_question))

    def test_fastapi_health_endpoint(self):
        client = TestClient(app.fastapi_app)
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "products": 5})

    def test_edge_cases_and_guardrails(self):
        summary, scores = app.image_product.classify_apparel_labels(None)
        self.assertIn("Please upload or select", summary)
        self.assertEqual(scores, {})

        self.assertEqual(app.review_product.classify_review("   "), "Please enter a review.")

        sql_warning = app._run_sql_assistant("DROP TABLE orders")
        self.assertIn("Only SELECT queries allowed", sql_warning)


if __name__ == "__main__":
    unittest.main()
