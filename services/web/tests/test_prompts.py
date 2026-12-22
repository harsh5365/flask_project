import os
import unittest
from contextlib import contextmanager
from unittest.mock import Mock
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.app import create_app
from app.database import create_database
from app.modules.access import require_user
from app.modules.access.entities import Account
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.schemas import Draft
from app.modules.prompts.services.prompt_service import PromptService


class PromptTests(unittest.TestCase):
    def test_input(self) -> None:
        self.assertEqual(Draft(title="Title", body="legacy").messages[0].role, "user")
        for invalid in (
            {},
            {"messages": []},
            {"body": " "},
            {"messages": [{"role": "other", "content": "Hi"}]},
            {"messages": [{"role": "system", "content": "  "}]},
            {"messages": [{"role": "user", "content": "x" * 6000}] * 2},
            {"body": "legacy", "messages": [{"role": "user", "content": "Hi"}]},
            {"body": "legacy", "tags": [" "]},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                Draft(title="Title", **invalid)

    @unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "PostgreSQL integration")
    def test_revision_access_and_restore(self) -> None:
        url = os.environ["TEST_DATABASE_URL"]
        engine = create_database(url)
        self.addCleanup(engine.dispose)
        app = create_app({"DATABASE_URL": url})
        owner = Account("issuer", str(uuid4()), False)
        other = Account("issuer", str(uuid4()), True)
        actor = owner
        app.dependency_overrides[require_user] = lambda: actor
        with engine.connect() as db, TestClient(app) as client:
            db.begin()

            @contextmanager
            def transaction():
                with db.begin_nested():
                    yield db

            repo = SQLPromptRepository(Mock(begin=transaction, connect=transaction))
            app.state.prompts = PromptService(repo, Mock())
            draft = {
                "title": "Translate",
                "tags": [" French ", "French"],
                "messages": [
                    {"role": "system", "content": "Translate to {{language}}"},
                    {"role": "user", "content": "  Hello\n"},
                    {"role": "assistant", "content": "Bonjour"},
                ],
            }
            response = client.post("/prompts", json=draft)
            self.assertEqual(response.status_code, 201, response.text)
            first = response.json()
            self.assertFalse(first["public"])
            self.assertEqual(first["tags"], ["French"])
            self.assertEqual(first["messages"], draft["messages"])
            path = "/prompts/" + first["id"]
            versions = path + "/versions"
            restore = versions + "/1/restore"
            self.assertEqual(client.get("/prompts/mine").json(), [first])
            actor = other
            self.assertEqual(client.get(versions).status_code, 404)
            actor = owner
            edit = {
                "title": "Revised",
                "body": "New",
                "note": "Simplify",
                "public": True,
            }
            second = client.put(path, json=edit).json()
            actor = other
            self.assertEqual(client.get("/prompts/mine").json(), [])
            self.assertEqual(
                client.get(versions).json(), [second, first | {"public": True}]
            )
            self.assertEqual(client.put(path, json=draft).status_code, 404)
            self.assertEqual(client.post(restore).status_code, 404)
            actor = owner
            third = client.post(restore).json()
            self.assertEqual(
                third,
                first | {"version": 3, "public": True, "note": "Restored version 1"},
            )
            self.assertEqual(client.get(versions).json()[1], second)
            client.put(path, json=draft).raise_for_status()
            self.assertFalse(client.post(versions + "/2/restore").json()["public"])
            actor = other
            for url in (path, versions):
                self.assertEqual(client.get(url).status_code, 404)
            self.assertEqual(client.post(restore).status_code, 404)
