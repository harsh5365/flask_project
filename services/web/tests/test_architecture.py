"""Run with TEST_DATABASE_URL pointing at a migrated PostgreSQL database."""

import os
import unittest
from contextlib import contextmanager
from unittest.mock import Mock
from uuid import uuid4

from sqlalchemy import text

from app.modules.analytics.jobs import ingest
from app.modules.prompts import jobs
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.services.prompt_service import PromptService
from app.modules.tasks.configurations.database import create_database, database_url


class ArchitectureTests(unittest.TestCase):
    def test_postgres_only(self) -> None:
        with self.assertRaises(ValueError):
            database_url("sqlite:///tasks.db")
        self.assertTrue(
            database_url("postgresql://localhost/tasks").startswith(
                "postgresql+psycopg:"
            )
        )

    @unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "PostgreSQL integration")
    def test_outbox_recovery_visibility_and_reporting(self) -> None:
        engine, _ = create_database(os.environ["TEST_DATABASE_URL"])
        self.addCleanup(engine.dispose)
        with engine.connect() as db:
            db.begin()

            @contextmanager
            def transaction():
                with db.begin_nested():
                    yield db

            # Keep all writes inside an outer rollback, including simulated worker commits.
            scoped = Mock(begin=transaction, connect=transaction)
            index = Mock()
            index.index.return_value = "Writing"
            service = PromptService(SQLPromptRepository(scoped), index)
            owner = str(uuid4())
            other = str(uuid4())

            savepoint = db.begin_nested()
            failed = service.save(owner, None, "rollback", "draft", False)
            savepoint.rollback()
            self.assertIsNone(service.get(owner, failed.id))
            self.assertFalse(
                db.scalar(
                    text("SELECT count(*) FROM prompts.outbox WHERE prompt_id=:id"),
                    {"id": failed.id},
                )
            )

            first = service.save(owner, None, "title", "first", True)
            self.assertIsNone(service.save(other, first.id, "bad", "edit", True))
            second = service.save(owner, first.id, "title", "second", True)
            self.assertEqual(second.version, 2)
            rows = db.execute(
                text("""
                SELECT queue, version, id FROM prompts.outbox WHERE prompt_id=:id
            """),
                {"id": first.id},
            )
            keys = {(queue, version): key for queue, version, key in rows}
            self.assertEqual(len(keys), 4)
            for version in (2, 1, 2):
                jobs.process(scoped, keys["indexing", version], index)
                ingest(scoped, keys["analytics", version])
            index.index.assert_called_once_with(second, owner)
            self.assertEqual(
                db.scalar(
                    text("""
                SELECT count(*) FROM analytics.event WHERE metadata->>'actor'=:actor
            """),
                    {"actor": owner},
                ),
                2,
            )
            index.search.return_value = [(first.id, 2)]
            self.assertEqual(service.search(other, "title"), [second])
            private = service.save(owner, first.id, "title", "third", False)
            self.assertEqual(service.search(other, "title"), [])
            self.assertIsNone(service.get(other, first.id))
            self.assertEqual(service.get(owner, first.id), private)
            index.search.return_value = [(first.id, 3)]
            self.assertEqual(service.search(other, "title"), [])
            self.assertEqual(service.search(owner, "title"), [private])
            db.execute(
                text("INSERT INTO credits.balance VALUES (:owner,1)"), {"owner": owner}
            )
            for value in (1, 2):
                db.execute(
                    text(
                        "UPDATE credits.balance SET amount=:value WHERE account_id=:owner"
                    ),
                    {"value": value, "owner": owner},
                )
                self.assertEqual(
                    db.scalar(
                        text("""
                    SELECT amount FROM analytics.balances WHERE account_id=:owner
                """),
                        {"owner": owner},
                    ),
                    value,
                )
