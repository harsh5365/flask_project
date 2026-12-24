import json
import os
import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

import httpx
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.app import create_app
from app.database import create_database
from app.modules.access import require_user
from app.modules.access.entities import Account
from app.modules.execution.repositories.http_provider import HTTPProvider
from app.modules.execution.repositories.sql_run_repository import SQLRunRepository
from app.modules.execution.services.run_service import RunService
from app.modules.prompts import LibraryService
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.services.prompt_service import PromptService


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "PostgreSQL integration")
class ExecutionTests(unittest.TestCase):
    def setUp(self) -> None:
        url = os.environ["TEST_DATABASE_URL"]
        engine = create_database(url)
        self.addCleanup(engine.dispose)
        self.db = self.enterContext(engine.connect())
        self.db.begin()

        @contextmanager
        def transaction():
            with self.db.begin_nested():
                yield self.db

        scoped = Mock(begin=transaction, connect=transaction)
        repo = SQLPromptRepository(scoped)
        self.prompts = PromptService(repo, Mock())
        self.owner = str(uuid4())
        self.runner = Account("issuer", str(uuid4()), False)
        self.actor = self.runner
        self.prompt = self.prompts.save(self.owner, None, "Title", "One", True).id
        self.save("Two {{name}}")
        self.request = {
            "prompt_id": str(self.prompt),
            "version": 2,
            "inputs": {"name": "Jane"},
            "settings": {
                "provider": "openai",
                "model": "gpt-4.1-mini",
                "temperature": 0,
            },
        }
        self.send = Mock()
        self.runs = SQLRunRepository(scoped)
        self.service = RunService(
            self.runs,
            LibraryService(repo, Mock()),
            HTTPProvider(httpx.MockTransport(self.send)),
            Fernet.generate_key().decode(),
        )
        app = create_app({"DATABASE_URL": url})
        app.state.execution = self.service
        app.dependency_overrides[require_user] = lambda: self.actor
        self.client = self.enterContext(TestClient(app))

    def save(self, body: str, public: bool = True) -> None:
        self.prompts.save(self.owner, self.prompt, "Title", body, public)

    def queue(self) -> UUID:
        provider = self.request["settings"]["provider"]
        if provider not in self.client.get("/runs/settings").json()["keys"]:
            self.client.put(
                f"/runs/keys/{provider}",
                headers={"X-Provider-Key": "example-secret-key"},
            ).raise_for_status()
        response = self.client.post("/runs", json=self.request)
        return UUID(response.raise_for_status().json()["id"])

    def test_pinned_version_history_and_expiry(self) -> None:
        key = self.queue()
        self.save("Three")
        self.assertIn(key, self.runs.pending(30))
        self.send.return_value = httpx.Response(
            200,
            text=(
                'data: {"choices":[{"delta":{"content":"Hi"}}]}\n\n'
                'data: {"choices":[],"usage":{"prompt_tokens":10,"completion_tokens":5}}\n\n'
                "data: [DONE]\n\n"
            ),
        )
        self.service.process(key)
        self.service.process(key)
        self.send.assert_called_once()
        sent = json.loads(self.send.call_args.args[0].content)
        self.assertEqual(sent["messages"][0]["content"], "Two Jane")
        path = f"/runs/{key}"
        result = self.client.get(path).json()
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["output"], "Hi")
        self.assertEqual(result["estimated_usd"], 0.000012)
        self.assertNotIn("example", str(result))
        self.assertEqual(
            self.client.get(f"/runs/settings?prompt={self.prompt}").json()["settings"],
            result["settings"],
        )
        self.assertEqual(self.client.get("/runs").json(), [result])
        self.assertEqual(json.loads(self.client.get(path + "/stream").text[6:]), result)
        for admin in (False, True):
            self.actor = Account("issuer", self.owner, admin)
            self.assertEqual(self.client.get("/runs").json(), [])
            self.assertEqual(self.client.get(path).status_code, 404)
            self.assertEqual(self.client.delete(path).status_code, 404)
        self.actor = self.runner
        self.db.execute(
            text(
                "UPDATE execution.run SET finished_at=now()-interval '3 days' WHERE id=:id"
            ),
            {"id": key},
        )
        self.runs.pending(2)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_no_replay(self) -> None:
        self.send.side_effect = httpx.ReadTimeout("ambiguous")
        key = self.queue()
        self.service.process(key)
        self.service.process(key)
        self.assertEqual(self.client.get(f"/runs/{key}").json()["status"], "failed")
        lost = self.queue()
        self.runs.claim(lost)
        self.db.execute(
            text(
                "UPDATE execution.run SET heartbeat=now()-interval '10 minutes' WHERE id=:id"
            ),
            {"id": lost},
        )
        self.runs.pending(30)
        self.service.process(lost)
        self.assertEqual(self.client.get(f"/runs/{lost}").json()["status"], "failed")
        self.send.assert_called_once()

    def test_cancel_and_revoke(self) -> None:
        key = self.queue()
        self.client.post(f"/runs/{key}/cancel").raise_for_status()
        self.service.process(key)
        self.client.delete(f"/runs/{key}").raise_for_status()
        key = self.queue()
        self.save("Hidden", False)
        self.service.process(key)
        self.send.assert_not_called()
        self.assertEqual(self.client.get(f"/runs/{key}").status_code, 404)
        self.assertEqual(self.client.get("/runs").json(), [])

    def test_partial_output(self) -> None:
        key = self.queue()

        def chunks(*args):
            yield "part"
            self.service.cancel(self.actor.subject, key)
            yield ""
            self.fail("stream should close")

        self.service.provider.stream = chunks
        self.service.process(key)
        result = self.client.get(f"/runs/{key}").json()
        self.assertEqual((result["status"], result["output"]), ("cancelled", "part"))

    @patch("app.modules.execution.repositories.http_provider.time.sleep")
    def test_rate_limit_then_invalid_key(self, sleep: Mock) -> None:
        self.send.side_effect = [httpx.Response(429), httpx.Response(401)]
        key = self.queue()
        self.service.process(key)
        self.assertEqual(self.send.call_count, 2)
        sleep.assert_called_once()
        self.assertIn("credentials", self.client.get(f"/runs/{key}").json()["error"])

    def test_claude(self) -> None:
        self.request["settings"] = {
            "provider": "anthropic",
            "model": "claude-haiku-4-5",
        }
        self.assertEqual(self.client.post("/runs", json=self.request).status_code, 422)
        self.send.return_value = httpx.Response(
            200,
            text=(
                'data: {"type":"message_start","message":{"usage":{"input_tokens":12}}}\n'
                'data: {"type":"content_block_delta","delta":{"text":"Hello"}}\n'
                'data: {"type":"message_delta","usage":{"output_tokens":3}}\n'
                'data: {"type":"message_stop"}\n'
            ),
        )
        key = self.queue()
        self.service.process(key)
        result = self.client.get(f"/runs/{key}").json()
        self.assertEqual(result["output"], "Hello")
        self.assertEqual(result["estimated_usd"], 0.000027)

    @patch("app.modules.execution.repositories.http_provider.time.sleep")
    def test_bounded_connect_retry(self, sleep: Mock) -> None:
        self.send.side_effect = httpx.ConnectError("offline")
        key = self.queue()
        self.service.process(key)
        self.assertEqual(self.send.call_count, 3)
        self.assertEqual(sleep.call_count, 3)
        self.assertEqual(self.client.get(f"/runs/{key}").json()["status"], "failed")

    def test_local_settings_and_truncated_stream(self) -> None:
        self.request["settings"] = {"max_tokens": 256}
        result = self.client.post("/runs", json=self.request).raise_for_status()
        key = UUID(result.json()["id"])
        self.send.return_value = httpx.Response(
            200, text='{"message":{"content":"first"},"done":false}\n'
        )
        self.service.process(key)
        self.send.assert_called_once()
        data = json.loads(self.send.call_args.args[0].content)
        self.assertEqual(data["options"], {"num_predict": 256})
        run = self.client.get(f"/runs/{key}").json()
        self.assertEqual((run["status"], run["output"]), ("failed", "first"))

    def test_preferences_without_execution(self) -> None:
        settings = self.request["settings"]
        self.client.put(
            f"/runs/settings?prompt={self.prompt}", json=settings
        ).raise_for_status()
        self.assertEqual(
            self.client.get(f"/runs/settings?prompt={self.prompt}").json()["settings"][
                "model"
            ],
            settings["model"],
        )
        self.assertEqual(self.client.get("/runs").json(), [])
        self.assertEqual(
            self.client.put(
                f"/runs/settings?prompt={self.prompt}",
                json={**settings, "api_key": "no"},
            ).status_code,
            422,
        )
        self.actor = Account("issuer", self.owner, True)
        self.assertEqual(
            self.client.get(f"/runs/settings?prompt={self.prompt}").json()["settings"][
                "provider"
            ],
            "ollama",
        )
        self.send.assert_not_called()

    def test_key_lifecycle(self) -> None:
        path = "/runs/keys/openai"
        secret = "example-secret-key"
        first = self.queue()
        saved = self.client.get("/runs/settings")
        self.assertNotIn(secret, saved.text)
        self.assertEqual(saved.json()["keys"], {"openai": "••••-key"})
        stored = self.db.scalar(
            text("SELECT credential FROM execution.provider_key WHERE actor=:actor"),
            {"actor": self.actor.subject},
        )
        self.assertNotIn(secret.encode(), stored)
        self.assertEqual(self.service.cipher.decrypt(stored).decode(), secret)
        self.actor = Account("issuer", self.owner, True)
        self.assertEqual(self.client.get("/runs/settings").json()["keys"], {})
        self.assertEqual(self.client.post("/runs", json=self.request).status_code, 422)
        self.client.delete(path).raise_for_status()
        self.actor = self.runner
        self.assertEqual(self.client.get(f"/runs/{first}").json()["status"], "queued")
        self.client.put(
            path, headers={"X-Provider-Key": "replacement-key-1234"}
        ).raise_for_status()
        second = self.queue()
        self.client.delete(path).raise_for_status()
        for job in [first, second]:
            self.service.process(job)
            self.assertEqual(
                self.client.get(f"/runs/{job}").json()["status"], "cancelled"
            )
        self.assertEqual(self.client.post("/runs", json=self.request).status_code, 422)
        self.send.assert_not_called()

    def test_distinct_prompt_preferences(self) -> None:
        other = self.prompts.save(self.owner, None, "Title", "Text", True).id
        path = f"/runs/settings?prompt={self.prompt}"
        self.client.put(
            path, json={"temperature": 0.45, "max_tokens": 250}
        ).raise_for_status()
        self.assertEqual(self.client.get(path).json()["settings"]["temperature"], 0.45)
        self.assertIsNone(
            self.client.get(f"/runs/settings?prompt={other}").json()["settings"][
                "temperature"
            ]
        )
        self.save("private", False)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.put(path, json={}).status_code, 404)

    def test_compatible_providers(self) -> None:
        for provider, model, host in [
            ("gemini", "gemini-3.5-flash-lite", "generativelanguage.googleapis.com"),
            ("gemini", "gemini-3.8-flash", "generativelanguage.googleapis.com"),
            ("openrouter", "openai/gpt-4.1-mini", "openrouter.ai"),
            ("qwen", "qwen-plus", "dashscope-intl.aliyuncs.com"),
            ("deepseek", "deepseek-flash", "api.deepseek.com"),
            ("zai", "glm-4.7", "api.z.ai"),
        ]:
            with self.subTest(provider=provider):
                self.request["settings"] = {
                    "provider": provider,
                    "model": model,
                    "max_tokens": 420,
                    "temperature": 0.5,
                }
                self.send.return_value = httpx.Response(
                    200,
                    text=(
                        'data: {"choices":[{"delta":{"content":"Hi"}}]}\n'
                        'data: {"choices":[],"usage":{"prompt_tokens":10,"completion_tokens":3}}\n'
                        "data: [DONE]\n"
                    ),
                )
                job = self.queue()
                self.service.process(job)
                req = self.send.call_args.args[0]
                self.assertEqual(req.url.host, host)
                self.assertEqual(
                    req.headers["Authorization"], "Bearer example-secret-key"
                )
                payload = json.loads(req.content)
                if provider == "gemini":
                    self.assertEqual(req.url.path, "/v1beta/openai/chat/completions")
                    self.assertTrue(payload["stream_options"]["include_usage"])
                self.assertEqual(
                    (payload["model"], payload["temperature"], payload["max_tokens"]),
                    (model, 0.5, 420),
                )
                result = self.client.get(f"/runs/{job}").json()
                self.assertEqual(
                    (result["status"], result["output"], result["output_tokens"]),
                    ("completed", "Hi", 3),
                )
