"""Commit with indexing paused, then check resumed delivery and cleanup."""

from time import monotonic, sleep
from uuid import uuid4

import httpx
from sqlalchemy import text

from app.modules.prompts.repositories.elastic_index import ElasticIndex
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.services.prompt_service import PromptService
from app.modules.tasks.configurations.database import create_database

engine, _ = create_database()
index = ElasticIndex()
service = PromptService(SQLPromptRepository(engine), index)
owner = str(uuid4())
first = service.save(owner, None, "Interview", "Write an interview question.", True)
key = first.id
try:
    current = service.save(
        owner, key, "Practice", "Prepare Python interview questions.", False
    )
    with engine.connect() as db:
        assert (
            db.scalar(
                text("""
            SELECT count(*) FROM prompts.outbox
            WHERE prompt_id=:key AND queue='indexing' AND finished_at IS NULL
        """),
                {"key": key},
            )
            == 2
        )
    print("Saved while indexing paused. Resume the indexing worker.", flush=True)
    deadline = monotonic() + 600
    while monotonic() < deadline:
        with engine.connect() as db:
            if (
                db.scalar(
                    text("""
                SELECT count(*) FROM analytics.event
                WHERE metadata->>'prompt_id'=:key
            """),
                    {"key": str(key)},
                )
                == 3
            ):
                break
        sleep(2)
    else:
        raise TimeoutError("Missing indexing or reporting events")
    httpx.post(index.url + "/_refresh").raise_for_status()
    assert current in service.search(owner, "Practice")
    assert current not in service.search(str(uuid4()), "Practice")
    print(
        "PostgreSQL, Redis, Celery, Ollama, Elasticsearch and analytics recovery passed."
    )
finally:
    with engine.begin() as db:
        db.execute(
            text("DELETE FROM analytics.event WHERE metadata->>'prompt_id'=:key"),
            {"key": str(key)},
        )
        for table, column in (
            ("outbox", "prompt_id"),
            ("version", "prompt_id"),
            ("prompt", "id"),
        ):
            db.execute(
                text(f"DELETE FROM prompts.{table} WHERE {column}=:key"), {"key": key}
            )
    httpx.delete(f"{index.url}/_doc/{key}")
