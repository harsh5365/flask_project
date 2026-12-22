"""Lease committed jobs. Expired leases recover from lost messages and worker exits."""

from uuid import UUID

from sqlalchemy import Engine, text

from app.modules.prompts.entities import Prompt
from app.modules.prompts.repositories.search_index import SearchIndex


def pending(engine: Engine) -> list[tuple[str, str]]:
    with engine.begin() as db:
        rows = db.execute(
            text("""
            WITH batch AS (
                SELECT id FROM prompts.outbox
                WHERE finished_at IS NULL AND available_at <= now()
                ORDER BY available_at LIMIT 50 FOR UPDATE SKIP LOCKED
            )
            UPDATE prompts.outbox j SET available_at=now()+interval '60 seconds'
            FROM batch WHERE batch.id=j.id RETURNING j.queue,j.id
        """)
        )
        return [(queue, str(key)) for queue, key in rows]


def process(engine: Engine, key: UUID, index: SearchIndex) -> None:
    with engine.begin() as db:
        job = db.execute(
            text("""
            UPDATE prompts.outbox j SET attempts=attempts+1, available_at=now()+interval '10 minutes'
            FROM prompts.prompt p JOIN prompts.version v
              ON (p.id,p.version)=(v.prompt_id,v.version)
            WHERE j.id=:key AND j.prompt_id=p.id AND j.queue='indexing'
              AND finished_at IS NULL AND available_at <= now()+interval '60 seconds'
            RETURNING p.id,p.version,title,body,public,owner_id,j.version AS requested
        """),
            {"key": key},
        ).first()
    if job is None:
        return

    category = None
    try:
        if job.version == job.requested:
            prompt = Prompt(job.id, job.version, job.title, job.body, job.public)
            category = index.index(prompt, job.owner_id)
    except Exception:
        with engine.begin() as db:
            db.execute(
                text("""
                UPDATE prompts.outbox SET available_at=now()+interval '15 seconds'
                WHERE id=:key AND finished_at IS NULL
            """),
                {"key": key},
            )
        raise

    with engine.begin() as db:
        if category:
            db.execute(
                text("""
                INSERT INTO prompts.outbox (prompt_id,version,queue,event_type,metadata)
                VALUES (:id,:version,'analytics','indexing.completed',
                        jsonb_build_object('category',CAST(:category AS text)))
                ON CONFLICT DO NOTHING
            """),
                {"id": job.id, "version": job.version, "category": category},
            )
        db.execute(
            text("UPDATE prompts.outbox SET finished_at=now() WHERE id=:key"),
            {"key": key},
        )
