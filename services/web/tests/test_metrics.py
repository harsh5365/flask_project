import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.app import create_app
from app.modules.access.entities import Account


class MetricsTests(unittest.TestCase):
    @patch.dict("os.environ", METRICS_PORT="0")
    @patch("app.app.start_http_server", return_value=(Mock(), Mock()))
    def test_activity_and_request_labels(self, _server: Mock) -> None:
        app = create_app()
        app.state.credits = Mock()
        auth = app.state.keycloak.authenticate = Mock()
        metrics = app.state.metrics
        headers = {"Authorization": "Bearer secret"}
        with TestClient(app, raise_server_exceptions=False) as client:
            self.assertEqual(client.get("/me").status_code, 401)
            self.assertEqual(metrics.active_users(), 0)
            with patch("app.metrics.monotonic", return_value=100):
                for subject in ("alice", "alice", "bob"):
                    auth.return_value = Account("issuer", subject, False)
                    self.assertEqual(client.get("/me", headers=headers).status_code, 200)
                self.assertEqual(metrics.active_users(), 2)
            with patch("app.metrics.monotonic", return_value=401):
                self.assertEqual(metrics.active_users(), 0)
            client.get("/openapi.json")
            client.get("/private-value")
            auth.side_effect = RuntimeError()
            self.assertEqual(client.get("/me", headers=headers).status_code, 500)
            self.assertEqual(metrics.inflight.collect()[0].samples[0].value, 0)
            counts = {(s.labels["route"], s.labels["status"]): s.value
                      for s in metrics.requests.collect()[0].samples if s.name.endswith("_total")}
            self.assertEqual(counts, {("/me", "401"): 1, ("/me", "200"): 3,
                                      ("/me", "500"): 1, ("unmatched", "404"): 1})
