import json
from dataclasses import asdict
from uuid import UUID, uuid4

from sqlalchemy import Connection, Engine, Row, text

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
        with self.engine.begin() as db:
            return self._save(db, actor, key, title, messages, public, tags, note)

    def _save(
        self,
        db: Connection,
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
        # Restore keeps the current visibility even if another edit just committed.
        statement = (
            """
            UPDATE prompts.prompt SET version=version+1, public=coalesce(:public,public),
                featured=featured AND coalesce(:public,public)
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

    def revision(self, actor: str, key: UUID, version: int) -> Prompt | None:
        with self.engine.connect() as db:
            row = db.execute(
                text(
                    SELECT
                    + """
                    WHERE p.id=:id AND v.version=:version AND (public OR owner_id=:actor)
                """
                ),
                {"id": key, "version": version, "actor": actor},
            ).first()
            return snapshot(row) if row else None

    def fork(self, actor: str, key: UUID, version: int) -> Prompt | None:
        with self.engine.begin() as db:
            # Serialize the copy with revocation. The new prompt has its own visibility.
            row = db.execute(
                text(
                    SELECT
                    + """
                    WHERE p.id=:id AND v.version=:version AND public FOR SHARE OF p
                """
                ),
                {"id": key, "version": version},
            ).first()
            if not row:
                return None
            source = snapshot(row)
            return self._save(
                db,
                actor,
                None,
                source.title,
                source.messages,
                False,
                source.tags,
                f"Forked from {key} v{version}",
            )

    def explore(self, featured: bool) -> list[Prompt]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    SELECT
                    + """
                WHERE p.version=v.version AND public AND (NOT :featured OR p.featured)
                ORDER BY p.featured DESC, v.created_at DESC, p.id
            """
                ),
                {"featured": featured},
            )
            return [snapshot(row) for row in rows]

    def saved(self, actor: str, collection: str) -> list[Prompt]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    SELECT
                    + """
                JOIN prompts.saved s ON s.prompt_id=p.id
                WHERE p.version=v.version AND (public OR owner_id=:actor)
                  AND s.account_id=:actor AND s.collection=:collection
                ORDER BY v.created_at DESC
            """
                ),
                {"actor": actor, "collection": collection},
            )
            return [snapshot(row) for row in rows]

    def remember(self, actor: str, key: UUID, collection: str) -> bool:
        with self.engine.begin() as db:
            params = {"actor": actor, "id": key, "collection": collection}
            if not db.scalar(
                text("""
                SELECT 1 FROM prompts.prompt
                WHERE id=:id AND (public OR owner_id=:actor) FOR SHARE
            """),
                params,
            ):
                return False
            db.execute(
                text("""
                INSERT INTO prompts.saved VALUES (:actor,:collection,:id)
                ON CONFLICT DO NOTHING
            """),
                params,
            )
            return True

    def forget(self, actor: str, key: UUID, collection: str) -> None:
        with self.engine.begin() as db:
            db.execute(
                text("""
                DELETE FROM prompts.saved
                WHERE account_id=:actor AND collection=:collection AND prompt_id=:id
            """),
                {"actor": actor, "id": key, "collection": collection},
            )

    def feature(self, key: UUID, enabled: bool) -> bool:
        with self.engine.begin() as db:
            return bool(
                db.scalar(
                    text("""
                UPDATE prompts.prompt SET featured=:enabled
                WHERE id=:id AND public RETURNING true
            """),
                    {"id": key, "enabled": enabled},
                )
            )
