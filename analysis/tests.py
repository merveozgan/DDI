from copy import deepcopy
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import DatabaseError
from django.test import TestCase

from analysis.models import Analysis


DRUG_A = {
    "drug_id": "DB01033",
    "name": "Mercaptopurine",
    "mapping_status": "provisional",
}

DRUG_B = {
    "drug_id": "DB01008",
    "name": "Busulfan",
    "mapping_status": "provisional",
}


def prediction_fixture():
    return {
        "api_version": "0.2.0",
        "model_version": "test-fixture",
        "graph_version": "test-graph",
        "drugbank_mapping_status": "provisional",
        "requested_drugs": [
            DRUG_A["drug_id"],
            DRUG_B["drug_id"],
        ],
        "drug_count": 2,
        "pair_count": 1,
        "successful_pairs": 1,
        "no_data_pairs": 0,
        "error_pairs": 0,
        "pairs": [
            {
                "drug_a": DRUG_A["drug_id"],
                "drug_b": DRUG_B["drug_id"],
                "drug_a_name": DRUG_A["name"],
                "drug_b_name": DRUG_B["name"],
                "status": "ok",
                "probability": None,
                "risk_level": "unknown",
                "max_side_effect_score": 0.85,
                "score_type": "uncalibrated_model_score",
                "side_effect_count": 100,
                "side_effects": [
                    {
                        "name": "Test effect " + str(i),
                        "score": 0.85 if i == 0 else 0.1,
                        "predicted_label": 1 if i == 0 else 0,
                    }
                    for i in range(100)
                ],
                "explanation_status": "partial",
                "explanation": [],
                "known_ddi_record": {
                    "found": True,
                    "source": "DRKG_DrugBank",
                },
            }
        ],
    }


class PagesTests(TestCase):

    def test_public_pages(self):
        for url in [
            "/",
            "/about/",
            "/drugs/",
            "/drugs/DB01033/",
        ]:
            self.assertEqual(
                self.client.get(url).status_code,
                200,
                url,
            )

    def test_protected_pages(self):
        urls = [
            "/analysis/",
            "/results/",
            "/history/",
        ]

        for url in urls:
            response = self.client.get(url)

            self.assertEqual(
                response.status_code, 302
            )

            self.assertIn(
                "/accounts/login/",
                response["Location"],
            )

        user = User.objects.create_user(
            username="page_user",
            password="Test-password-2026",
        )

        self.client.force_login(user)

        for url in urls:
            self.assertEqual(
                self.client.get(url).status_code,
                200,
                url,
            )


class DrugApiTests(TestCase):

    @patch("analysis.views.sumgnn_client.search_drugs")
    def test_search_forwarding(self, search):
        search.return_value = (
            {"results": [DRUG_A]}, 200
        )

        response = self.client.get(
            "/api/drugs/?q=Mercap"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["results"],
            [DRUG_A],
        )

        search.assert_called_once_with("Mercap")

    @patch("analysis.views.sumgnn_client.search_drugs")
    def test_detail(self, search):
        search.return_value = (
            {"results": [DRUG_A]}, 200
        )

        response = self.client.get(
            "/api/drugs/DB01033/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["name"],
            "Mercaptopurine",
        )

        search.assert_called_once_with("DB01033")

    @patch("analysis.views.sumgnn_client.search_drugs")
    def test_unknown_drug(self, search):
        search.return_value = (
            {"results": []}, 200
        )

        response = self.client.get(
            "/api/drugs/DB99999/"
        )

        self.assertEqual(response.status_code, 404)

        self.assertEqual(
            response.json()["error"]["code"],
            "UNKNOWN_DRUG",
        )

    @patch("analysis.views.sumgnn_client.search_drugs")
    def test_catalog_service_unavailable(self, search):
        search.return_value = (
            {
                "error": {
                    "code": "MODEL_UNAVAILABLE",
                    "message": "Test service unavailable",
                }
            },
            503,
        )

        response = self.client.get(
            "/api/drugs/?q=Mercap"
        )

        self.assertEqual(response.status_code, 503)


class PredictApiTests(TestCase):

    def setUp(self):
        self.body = {
            "drugs": ["DB01033", "DB01008"]
        }

    def predict(self):
        return self.client.post(
            "/api/predict/",
            self.body,
            content_type="application/json",
        )

    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_prediction_forwarding(self, predict):
        fixture = prediction_fixture()
        predict.return_value = (fixture, 200)

        response = self.predict()

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(
            result["pairs"],
            fixture["pairs"],
        )

        self.assertEqual(
            len(result["pairs"][0]["side_effects"]),
            100,
        )

        self.assertIsNone(
            result["pairs"][0]["probability"]
        )

        self.assertEqual(
            result["pairs"][0]["risk_level"],
            "unknown",
        )

        predict.assert_called_once_with(self.body)

    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_mock_response_rejected(self, predict):
        fixture = prediction_fixture()
        fixture["model_version"] = "mock"

        predict.return_value = (fixture, 200)

        response = self.predict()

        self.assertEqual(response.status_code, 502)
        self.assertEqual(Analysis.objects.count(), 0)

    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_invalid_response_rejected(self, predict):
        predict.return_value = (
            {"pairs": []}, 200
        )

        response = self.predict()

        self.assertEqual(response.status_code, 502)
        self.assertEqual(Analysis.objects.count(), 0)

    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_service_unavailable(self, predict):
        error = {
            "error": {
                "code": "MODEL_UNAVAILABLE",
                "message": "Test service unavailable",
            }
        }

        predict.return_value = (error, 503)

        response = self.predict()

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), error)
        self.assertEqual(Analysis.objects.count(), 0)

    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_upstream_validation_error(self, predict):
        error = {
            "error": {
                "code": "TOO_FEW_DRUGS",
                "message": "At least two drugs required",
            }
        }

        predict.return_value = (error, 422)

        response = self.client.post(
            "/api/predict/",
            {"drugs": ["DB01033"]},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json(), error)


class HistoryApiTests(TestCase):

    def setUp(self):
        self.a = User.objects.create_user(
            username="user_a",
            password="Test-password-A-2026",
        )

        self.b = User.objects.create_user(
            username="user_b",
            password="Test-password-B-2026",
        )

    def predict(self):
        return self.client.post(
            "/api/predict/",
            {"drugs": ["DB01033", "DB01008"]},
            content_type="application/json",
        )

    def test_history_requires_login(self):
        response = self.client.get("/api/history/")

        self.assertIn(
            response.status_code,
            (401, 403),
        )

    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_anonymous_prediction_not_saved(self, predict):
        predict.return_value = (
            prediction_fixture(), 200
        )

        response = self.predict()

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            response.json()["history_saved"]
        )

        self.assertEqual(Analysis.objects.count(), 0)

    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_server_side_history_storage(self, predict):
        fixture = prediction_fixture()
        predict.return_value = (fixture, 200)

        self.client.force_login(self.a)

        response = self.predict()

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertTrue(result["history_saved"])

        record = Analysis.objects.get(
            pk=result["history_id"]
        )

        self.assertEqual(record.user, self.a)

        self.assertEqual(
            record.result["pairs"],
            fixture["pairs"],
        )

        self.assertIn("t", record.result)
        self.assertIn("names", record.result)

    def test_client_history_insertion_blocked(self):
        self.client.force_login(self.a)

        response = self.client.post(
            "/api/history/",
            prediction_fixture(),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 405)
        self.assertEqual(Analysis.objects.count(), 0)

    def test_per_user_history(self):
        record = Analysis.objects.create(
            user=self.a,
            result=prediction_fixture(),
        )

        self.client.force_login(self.a)

        response = self.client.get("/api/history/")

        self.assertEqual(
            len(response.json()["results"]),
            1,
        )

        self.client.force_login(self.b)

        response = self.client.get("/api/history/")

        self.assertEqual(
            response.json()["results"],
            [],
        )

        response = self.client.delete(
            "/api/history/" + str(record.pk) + "/"
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Analysis.objects.filter(
                pk=record.pk
            ).exists()
        )

        self.client.force_login(self.a)

        response = self.client.delete(
            "/api/history/" + str(record.pk) + "/"
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Analysis.objects.filter(
                pk=record.pk
            ).exists()
        )

    @patch("analysis.views.Analysis.objects.create")
    @patch("analysis.views.sumgnn_client.predict_drugs")
    def test_database_failure_preserves_prediction(
        self, predict, create
    ):
        fixture = prediction_fixture()

        predict.return_value = (fixture, 200)

        create.side_effect = DatabaseError(
            "Controlled test database failure"
        )

        self.client.force_login(self.a)

        with self.assertLogs(
            "analysis.views",
            level="ERROR",
        ):
            response = self.predict()

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            response.json()["history_saved"]
        )

        self.assertEqual(
            response.json()["pairs"],
            fixture["pairs"],
        )
