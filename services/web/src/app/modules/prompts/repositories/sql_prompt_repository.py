import json
from dataclasses import asdict
from uuid import UUID, uuid4

from sqlalchemy import Engine, Row, text

from app.modules.prompts.entities import Prompt
from app.modules.prompts.message import Message

SELECT = """
    SELECT p.id,v.version,title,body,public,messages,tags,note
    FROM prompts.prompt p JOIN prompts.version v ON p.id=v.prompt_id
"""


def snapshot(row: Row) -> Prompt:
    return Prompt(
        row.id,
        row.version,
        row.title,
        row.body,
        row.public,
        tuple(Message(**m) for m in row.messages),
        tuple(row.tags),
        row.note,
    )


class SQLPromptRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def save(
        self,
        actor: str,
        key: UUID | None,
        title: str,
        messages: tuple[Message, ...],
        public: bool | None,
        tags: tuple[str, ...],
        note: str | None,
    ) -> Prompt | None:
        body = "\n".join(m.content for m in messages)
        params = {
            "id": key or uuid4(),
            "actor": actor,
            "title": title,
            "body": body,
            "messages": json.dumps([asdict(m) for m in messages]),
            "tags": list(tags),
            "note": note,
            "public": public,
        }
        with self.engine.begin() as db:
            # Restore keeps the current visibility even if another edit just committed.
            statement = (
                """
                UPDATE prompts.prompt SET version=version+1, public=coalesce(:public,public)
                WHERE id=:id AND owner_id=:actor RETURNING version,public
                """
                if key
                else """
                INSERT INTO prompts.prompt (id,owner_id,public,version)
                VALUES (:id,:actor,:public,1) RETURNING version,public
                """
            )
            row = db.execute(text(statement), params).first()
            if row is None:
                return None
            params.update(
                version=row.version,
                public=row.public,
                event="prompt.revised" if key else "prompt.created",
            )
            db.execute(
                text("""
                INSERT INTO prompts.version (prompt_id,version,title,body,messages,tags,note)
                VALUES (:id,:version,:title,:body,CAST(:messages AS jsonb),:tags,:note)
            """),
                params,
            )
            db.execute(
                text("""
                INSERT INTO prompts.outbox (prompt_id,version,queue,event_type,metadata)
                SELECT :id,:version,queue,:event,
                       jsonb_build_object('actor', CAST(:actor AS text), 'public', :public)
                FROM (VALUES ('analytics'),('indexing')) AS queues(queue)
            """),
                params,
            )
            return Prompt(
                params["id"], row.version, title, body, row.public, messages, tags, note
            )

    def visible(self, actor: str, keys: list[UUID]) -> dict[UUID, Prompt]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    SELECT
                    + """
                WHERE p.version=v.version AND id=ANY(:keys) AND (public OR owner_id=:actor)
            """
                ),
                {"keys": keys, "actor": actor},
            )
            return {row.id: snapshot(row) for row in rows}

    def owned(self, actor: str) -> list[Prompt]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    SELECT
                    + """
                WHERE p.version=v.version AND owner_id=:actor ORDER BY v.created_at DESC
            """
                ),
                {"actor": actor},
            )
            return [snapshot(row) for row in rows]

    def history(self, actor: str, key: UUID) -> list[Prompt]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    SELECT
                    + """
                WHERE p.id=:key AND (public OR owner_id=:actor) ORDER BY v.version DESC
            """
                ),
                {"key": key, "actor": actor},
            )
            return [snapshot(row) for row in rows]
