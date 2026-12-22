from uuid import UUID

from sqlalchemy import Engine, text


def ingest(engine: Engine, key: UUID) -> None:
    with engine.begin() as db:
        db.execute(
            text("""
            WITH event AS (
                UPDATE prompts.outbox SET finished_at=now()
                WHERE id=:key AND queue='analytics' AND finished_at IS NULL
                RETURNING *
            )
            INSERT INTO analytics.event
            SELECT id,occurred_at,event_type,
                   metadata || jsonb_build_object('prompt_id',prompt_id,'version',version)
            FROM event ON CONFLICT DO NOTHING
        """),
            {"key": key},
        )


def refresh(engine: Engine) -> None:
    with engine.begin() as db:
        db.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY analytics.activity"))
