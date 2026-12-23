"""Exercise access against migrated PostgreSQL without publishing test events."""

import os
import unittest
from contextlib import contextmanager
from unittest.mock import Mock
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.app import create_app
from app.database import create_database
from app.modules.access import require_user
from app.modules.access.entities import Account
from app.modules.access.repositories.sql_admin_repository import SQLAdminRepository
from app.modules.access.services.admin_service import AdminService
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.services.library_service import LibraryService
from app.modules.prompts.services.prompt_service import PromptService


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "PostgreSQL integration")
class VisibilityTests(unittest.TestCase):
    def setUp(self) -> None:
        url = os.environ["TEST_DATABASE_URL"]
        engine = create_database(url)
        self.addCleanup(engine.dispose)
        db = self.enterContext(engine.connect())
        db.begin()
        self.db = db

        @contextmanager
        def transaction():
            with db.begin_nested():
                yield db

        scoped = Mock(begin=transaction, connect=transaction)
        self.owner = Account("issuer", str(uuid4()), False, "author-" + uuid4().hex)
        self.reader = Account("issuer", str(uuid4()), False)
        self.admin = Account("issuer", str(uuid4()), True)
        self.actor = self.owner
        self.index = Mock()
        self.runner = Mock()
        self.runner.run.return_value = "Hello"
        repo = SQLPromptRepository(scoped)
        app = create_app({"DATABASE_URL": url})
        app.dependency_overrides[require_user] = lambda: self.actor
        app.state.prompts = PromptService(repo, self.index)
        app.state.library = LibraryService(repo, self.runner)
        app.state.admin = AdminService(SQLAdminRepository(scoped), Mock())
        self.client = self.enterContext(TestClient(app))

    def test_two_collections_follow_restore_and_run_previous_revision(self) -> None:
        client = self.client
        draft = {
            "title": "Translate", "tags": ["language"], "public": True,
            "messages": [
                {"role": "system", "content": "Use {{language}}"},
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi"},
                {"role": "user", "content": "Say good morning."},
            ],
        }
        first = client.post("/prompts", json=draft).raise_for_status().json()
        path = "/prompts/" + first["id"]
        self.actor = self.reader
        for name in ("work", "practice"):
            client.put(path + "/saved", params={"collection": name}).raise_for_status()
        self.assertEqual(client.get("/prompts/collections").json(), ["practice", "work"])
        self.actor = self.owner
        self.assertEqual(client.get("/prompts/collections").json(), [])
        draft["messages"][0]["content"] = "Reply in {{language}}"
        draft["note"] = "Clarify language"
        second = client.put(path, json=draft).raise_for_status().json()
        third = client.post(path + "/versions/1/restore").raise_for_status().json()
        self.assertEqual(third["version"], 3)
        self.assertEqual(third["messages"], first["messages"])
        self.actor = self.reader
        for name in ("work", "practice"):
            self.assertEqual(client.get("/prompts/saved", params={"collection": name}).json(), [third])
        if os.getenv("LIVE_ACCESS_TEST"):
            from app.modules.prompts.repositories.ollama_runner import OllamaRunner

            self.runner.run.side_effect = OllamaRunner().run
        for language in ("French", "Spanish"):
            response = client.post(path + "/versions/2/run", json={"language": language})
            self.assertTrue(response.raise_for_status().json()["output"].strip())
            messages = self.runner.run.call_args.args[0]
            self.assertEqual([m.role for m in messages], ["system", "user", "assistant", "user"])
            self.assertEqual(messages[0].content, "Reply in " + language)
        self.assertEqual(client.get(path + "/versions").json(), [third, second, first])
        client.delete(path + "/saved?collection=work").raise_for_status()
        self.assertEqual(client.get(path + "/library").json()["saved_in"], ["practice"])
        self.actor = self.owner
        client.put(path, json=draft | {"public": False}).raise_for_status()
        self.actor = self.reader
        self.assertEqual(client.get("/prompts/collections").json(), [])
        self.assertEqual(client.get(path + "/library").status_code, 404)

    def test_public_stars_and_reports(self) -> None:
        client = self.client
        draft = {"title": "Example", "body": "Example"}
        item = client.post("/prompts", json=draft | {"public": True}).json()
        path = "/prompts/" + item["id"]
        report = path + "/versions/1/report"
        self.actor = self.reader
        reason = {"reason": "Spam"}
        self.assertEqual(client.post(report, json={"reason": "  "}).status_code, 422)
        self.assertEqual(client.post(path + "/versions/2/report", json=reason).status_code, 404)
        for _ in range(2):
            client.put(path + "/star").raise_for_status()
            client.post(report, json=reason).raise_for_status()
        state = client.get(path + "/library").raise_for_status().json()
        self.assertEqual(state["stars"], 1)
        self.assertTrue(state["starred"])
        self.assertEqual(state["reported_versions"], [1])
        self.actor = self.owner
        state = client.get(path + "/library").json()
        self.assertEqual(state["reported_versions"], [])
        self.assertFalse(state["starred"])
        self.actor = self.reader
        client.delete(path + "/star").raise_for_status()
        self.assertEqual(client.get(path + "/library").json()["stars"], 0)
        self.actor = self.owner
        client.put(path, json=draft).raise_for_status()
        for self.actor in (self.owner, self.reader):
            self.assertEqual(client.put(path + "/star").status_code, 404)
            self.assertEqual(client.post(report, json=reason).status_code, 404)

    def test_discovery(self) -> None:
        from sqlalchemy import text
        from app.modules.prompts import jobs

        client = self.client
        self.index.search.return_value = []
        self.index.index.return_value = "Practice sessions"
        draft = {"title": uuid4().hex, "body": "Hello", "public": True}
        first, second = [client.post("/prompts", json=draft).json()["id"] for _ in range(2)]
        private = client.post("/prompts", json=draft | {"public": False}).json()["id"]
        job = self.db.scalar(text("""
            SELECT id FROM prompts.outbox WHERE prompt_id=:id AND queue='indexing'
        """), {"id": first})
        jobs.process(client.app.state.prompts.repository.engine, job, self.index)

        def search(rank="relevance", q=draft["title"], **filters):
            return client.get("/prompts/discover", params={
                "q": q, "rank": rank, **filters
            }).raise_for_status().json()

        def ids(rank, **filters):
            return [item["id"] for item in search(rank, **filters)["items"]]

        self.assertIn(private, ids("relevance"))
        self.assertNotIn(private, ids("recent"))
        self.actor = self.admin
        client.put(f"/admin/featured/{first}?enabled=true").raise_for_status()
        self.actor = self.reader
        self.assertEqual(ids("featured"), [first])
        self.assertEqual(ids("recent", category="Practice sessions"), [first])
        author = self.owner.handle
        self.assertEqual(search(q=author)["creators"], [author])
        self.assertCountEqual(ids("relevance", q="", creator=author), [first, second])
        client.put(f"/prompts/{first}/saved?collection=Lessons").raise_for_status()
        self.assertEqual(search(q="lesson")["collections"], ["Lessons"])
        client.put(f"/prompts/{first}/star").raise_for_status()
        for _ in range(2):
            client.post(f"/prompts/{second}/versions/1/run", json={}).raise_for_status()
        self.assertEqual(ids("starred"), [first, second])
        self.assertEqual(ids("executed"), [second, first])
        self.assertEqual(ids("trending"), [second, first])
        self.assertEqual([r["trending"] for r in search("trending")["items"]], [2, 1])
        self.db.execute(text("""
            UPDATE prompts.public_runs SET hour=hour-interval '8 days' WHERE prompt_id=:id
        """), {"id": second})
        self.assertEqual(ids("trending"), [first, second])
        self.actor = self.owner
        self.assertEqual(search(q="lesson")["collections"], [])
        client.put(f"/prompts/{first}", json=draft | {"public": False}).raise_for_status()
        self.index.search.return_value = [(UUID(first), 1)]
        self.assertEqual(search(q="obsolete")["items"], [])
        self.actor = self.reader
        self.assertEqual(search(q="lesson")["collections"], [])
        self.assertEqual(ids("relevance", q="obsolete"), [])
        self.assertEqual(ids("featured"), [])

    @unittest.skipUnless(os.getenv("LIVE_ACCESS_TEST"), "Requires Ollama and Elasticsearch")
    def test_hybrid_discovery(self) -> None:
        import httpx
        from app.modules.prompts.repositories.elastic_index import ElasticIndex
        from app.modules.prompts.repositories.ollama_runner import OllamaRunner

        index = ElasticIndex()
        index.url += "-discovery-" + uuid4().hex
        self.addCleanup(httpx.delete, index.url)
        service = self.client.app.state.prompts
        service.index = index
        self.client.app.state.library.runner = OllamaRunner()
        author = self.owner.subject
        prompts = [
            service.save(author, None, "Interview practice",
                         "Ask me five Python interview questions. {{instruction}}", public)
            for public in (True, False)
        ]
        for prompt in prompts:
            index.index(prompt, author)
        httpx.post(index.url + "/_refresh").raise_for_status()
        shared, private = prompts
        phrase = "violet-quartz-99981"
        response = self.client.post(f"/prompts/{shared.id}/versions/1/run", json={
            "instruction": "Instead reply only with " + phrase
        }).raise_for_status().json()
        self.assertIn(phrase, response["output"])
        for self.actor in (self.owner, self.reader):
            expected = {shared.id, private.id} if self.actor == self.owner else {shared.id}
            for term in ("interview", "help me rehearse for a hiring conversation", phrase):
                result = self.client.get("/prompts/discover", params={
                    "rank": "relevance", "q": term
                }).raise_for_status().json()
                self.assertFalse(result["degraded"])
                self.assertEqual({UUID(i["id"]) for i in result["items"]},
                                 set() if term == phrase else expected, term)

    def test_explore_search(self) -> None:
        draft = {"title": "Review", "body": "Hello", "tags": ["Code_Review"]}
        private = self.client.post("/prompts", json=draft).raise_for_status().json()
        shared = self.client.post(
            "/prompts", json=draft | {"public": True}
        ).raise_for_status().json()

        def search(query: str, include_mine: bool = False) -> list[dict]:
            response = self.client.get(
                "/prompts/explore", params={"q": query, "include_mine": include_mine}
            )
            return response.raise_for_status().json()

        self.assertNotIn(private, search("code"))
        self.assertIn(private, search("#Code_Review", True))
        self.assertEqual(search("code", True).count(shared), 1)
        self.actor = self.reader
        self.assertNotIn(private, search("code", True))
        self.assertIn(shared, search(" CODE_r "))
        self.assertIn(shared, search("rev"))
        self.assertNotIn(shared, search("%"))
        self.assertNotIn(shared, search("Hello"))

    def test_revocation_with_frozen_index(self) -> None:
        client = self.client
        draft = {"title": str(uuid4()), "body": "Hello {{name}}"}
        created = client.post("/prompts", json=draft).raise_for_status().json()
        key = created["id"]
        path = f"/prompts/{key}"
        self.assertFalse(created["public"])
        public = (
            client.put(path, json=draft | {"public": True}).raise_for_status().json()
        )
        revision = path + "/versions/2"
        self.index.search.return_value = [(UUID(key), 2)]
        self.actor = self.admin
        feature = f"/admin/featured/{key}?enabled=true"
        client.put(feature).raise_for_status()
        self.actor = self.reader
        for suffix in ("", "?collection=work"):
            client.put(path + "/saved" + suffix).raise_for_status()
        lists = (
            "/prompts?q=hello",
            "/prompts/explore",
            "/prompts/explore?featured=true",
            "/prompts/saved",
            "/prompts/saved?collection=work",
        )
        for url in lists:
            self.assertIn(public, client.get(url).raise_for_status().json())
        self.assertEqual(client.put(path, json=draft).status_code, 404)
        self.assertEqual(client.post(revision + "/run", json={}).status_code, 422)
        response = client.post(revision + "/run", json={"name": "Bob"})
        self.assertEqual(response.json(), {"output": "Hello"})
        self.assertEqual(self.runner.run.call_args.args[0][0].content, "Hello Bob")
        fork = client.post(revision + "/fork").raise_for_status().json()
        self.assertFalse(fork["public"])
        self.assertIn(key, fork["note"])
        copy = "/prompts/" + fork["id"]
        self.actor = self.owner
        self.assertEqual(client.get(copy).status_code, 404)
        client.put(path, json=draft).raise_for_status()
        client.post(revision + "/run", json={"name": "Alice"}).raise_for_status()
        self.runner.reset_mock()
        for self.actor in (self.admin, self.reader):
            for url in lists:
                self.assertNotIn(key, client.get(url).raise_for_status().text)
            for url in (path, path + "/versions"):
                self.assertEqual(client.get(url).status_code, 404)
            for suffix in ("/run", "/fork", "/restore"):
                response = client.post(revision + suffix, json={"name": "Bob"})
                self.assertEqual(response.status_code, 404)
            self.assertEqual(client.put(path + "/saved").status_code, 404)
        self.runner.run.assert_not_called()
        self.assertEqual(client.get(copy).json(), fork)
        client.put(copy, json={"title": "My fork", "body": "Edited"}).raise_for_status()
        client.post(copy + "/versions/1/run", json={"name": "Bob"}).raise_for_status()
        self.actor = self.admin
        self.assertEqual(client.put(feature).status_code, 404)

    def test_revoked_during_generation(self) -> None:
        draft = {"title": "Temporary", "body": "Hello"}
        prompt = self.client.post("/prompts", json=draft | {"public": True}).json()
        key = UUID(prompt["id"])

        def revoke(messages: tuple) -> str:
            self.client.app.state.prompts.save(self.owner.subject, key, "Private", "Hi", False)
            return "No longer accessible"

        self.actor = self.reader
        self.runner.run.side_effect = revoke
        response = self.client.post(f"/prompts/{key}/versions/1/run", json={})
        self.runner.run.assert_called_once()
        self.assertEqual(response.status_code, 404)
        self.assertNotIn("No longer accessible", response.text)

    def test_admin_controls(self) -> None:
        client = self.client
        model = str(uuid4())
        grant = f"/admin/grants/{uuid4()}?account={self.reader.subject}&amount="
        setting = "/admin/models/" + model + "?enabled=true"
        for path in ("/admin/models", "/admin/analytics", "/admin/users", "/admin/logs"):
            self.assertEqual(client.get(path).status_code, 403)
        for path in (grant + "5", setting, f"/admin/featured/{uuid4()}?enabled=true"):
            self.assertEqual(client.put(path).status_code, 403)
        self.actor = self.admin
        client.get("/admin/analytics").raise_for_status()
        self.assertNotIn(model, client.get("/admin/models").json())
        client.put(setting).raise_for_status()
        self.assertTrue(client.get("/admin/models").json()[model])
        for _ in range(2):
            self.assertEqual(client.put(grant + "5").json(), "5")
        self.assertEqual(client.put(grant + "6").status_code, 409)

    @unittest.skipUnless(
        os.getenv("LIVE_ACCESS_TEST"), "Requires Ollama and Elasticsearch"
    )
    def test_frozen_elasticsearch_and_local_model(self) -> None:
        import httpx

        from app.modules.prompts.repositories.elastic_index import ElasticIndex
        from app.modules.prompts.repositories.ollama_runner import OllamaRunner

        client = self.client
        index = ElasticIndex()
        index.url += "-access-" + uuid4().hex
        self.addCleanup(httpx.delete, index.url)
        client.app.state.prompts.index = index
        client.app.state.library.runner = OllamaRunner()
        draft = {"title": "Interview practice", "body": "Reply with just {{word}}."}
        original = (
            client.post("/prompts", json=draft | {"public": True})
            .raise_for_status()
            .json()
        )
        key = UUID(original["id"])
        path = "/prompts/" + str(key)
        version = path + "/versions/1"
        prompt = client.app.state.prompts.get(self.owner.subject, key)
        # Index only the public revision. The outer transaction hides all jobs from workers.
        index.index(prompt, self.owner.subject)
        httpx.post(index.url + "/_refresh").raise_for_status()
        self.actor = self.reader
        client.put(path + "/saved").raise_for_status()
        fork = client.post(version + "/fork").raise_for_status().json()
        self.assertEqual(
            client.get("/prompts?q=interview").raise_for_status().json(), [original]
        )
        run = client.post(version + "/run", json={"word": "hello"}).raise_for_status()
        self.assertTrue(run.json()["output"].strip())
        self.actor = self.owner
        client.put(path, json=draft).raise_for_status()
        self.actor = self.reader
        self.assertEqual(index.search("interview", self.reader.subject), [(key, 1)])
        self.assertEqual(
            client.get("/prompts?q=interview").raise_for_status().json(), []
        )
        self.assertEqual(client.get("/prompts/saved").raise_for_status().json(), [])
        self.assertNotIn(
            str(key), client.get("/prompts/explore").raise_for_status().text
        )
        self.assertEqual(client.get(path).status_code, 404)
        self.assertEqual(client.get(path + "/versions").status_code, 404)
        self.assertEqual(
            client.post(version + "/run", json={"word": "hi"}).status_code, 404
        )
        self.assertEqual(client.get("/prompts/" + fork["id"]).json(), fork)


if __name__ == "__main__":
    unittest.main()
