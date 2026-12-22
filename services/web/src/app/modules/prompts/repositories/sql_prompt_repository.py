from uuid import UUID, uuid4

from sqlalchemy import Engine, text

from app.modules.prompts.entities import Prompt


class SQLPromptRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def save(
        self, actor: str, key: UUID | None, title: str, body: str, public: bool
    ) -> Prompt | None:
        params = {
            "id": key or uuid4(),
            "actor": actor,
            "title": title,
            "body": body,
            "public": public,
        }
        with self.engine.begin() as db:
            # UPDATE serializes concurrent authors and checks ownership under the same lock.
            statement = (
                """
                UPDATE prompts.prompt SET version=version+1, public=:public
                WHERE id=:id AND owner_id=:actor RETURNING version
            """
                if key
                else """
                INSERT INTO prompts.prompt VALUES (:id,:actor,:public,1) RETURNING version
            """
            )
            version = db.scalar(text(statement), params)
            if version is None:
                return None
            params.update(
                version=version, event="prompt.revised" if key else "prompt.created"
            )
            db.execute(
                text("""
                INSERT INTO prompts.version (prompt_id,version,title,body)
                VALUES (:id,:version,:title,:body)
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
            return Prompt(params["id"], version, title, body, public)

    def visible(self, actor: str, keys: list[UUID]) -> dict[UUID, Prompt]:
        with self.engine.connect() as db:
            rows = db.execute(
                text("""
                SELECT id,p.version,title,body,public FROM prompts.prompt p
                JOIN prompts.version v ON (p.id,p.version)=(v.prompt_id,v.version)
                WHERE id=ANY(:keys) AND (public OR owner_id=:actor)
            """),
                {"keys": keys, "actor": actor},
            )
            return {row.id: Prompt(*row) for row in rows}
