import os
import unittest
from unittest.mock import Mock, patch

import httpx

from app.modules.execution.repositories.http_model_directory import HTTPModelDirectory
from app.modules.execution.services.catalog import refresh_models


class CatalogTests(unittest.TestCase):
    @patch.dict(os.environ, {"CATALOG_GEMINI_API_KEY": "test"}, clear=True)
    def test_refresh_filters_and_isolates_providers(self):
        def respond(request):
            if request.url.path == "/api/tags":
                return httpx.Response(
                    200,
                    json={
                        "models": [{"name": "qwen3-embedding:1"}, {"name": "local:1"}]
                    },
                )
            if request.url.host == "generativelanguage.googleapis.com":
                self.assertEqual(request.headers["x-goog-api-key"], "test")
                if not request.url.params:
                    return httpx.Response(
                        200, json={"models": [], "nextPageToken": "next"}
                    )
                self.assertEqual(request.url.params["pageToken"], "next")
                return httpx.Response(
                    200,
                    json={
                        "models": [
                            {
                                "name": "models/gemini-new",
                                "supportedGenerationMethods": ["generateContent"],
                            }
                        ]
                    },
                )
            self.assertNotIn("x-goog-api-key", request.headers)
            if request.url.host == "models.dev":
                model = {"modalities": {"input": ["text"], "output": ["text"]}}
                return httpx.Response(
                    200,
                    json={
                        "openai": {
                            "models": {
                                "a": dict(model, id="gpt-old", release_date="2025"),
                                "b": dict(model, id="gpt-new", release_date="2026"),
                                "c": dict(model, id="gpt-image"),
                            }
                        },
                        "zai": {"models": {}},
                    },
                )
            return httpx.Response(503)

        runs = Mock()
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            with self.assertLogs(level="WARNING"):
                refresh_models(runs, HTTPModelDirectory(client))
        self.assertEqual(runs.replace_catalog.call_count, 3)
        runs.replace_catalog.assert_any_call("ollama", ["local:1"], "Installed")
        runs.replace_catalog.assert_any_call("gemini", ["gemini-new"], "Provider API")
        runs.replace_catalog.assert_any_call(
            "openai", ["gpt-new", "gpt-old"], "Models.dev"
        )
