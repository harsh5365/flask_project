import json
from dataclasses import asdict
from uuid import UUID, uuid4

from sqlalchemy import Connection, Engine, Row, text

from app.modules.prompts.discovery import Ranking
from app.modules.prompts.discovery_item import DiscoveryItem
from app.modules.prompts.entities import Prompt
from app.modules.prompts.library_state import LibraryState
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
                published_at=CASE WHEN NOT coalesce(:public,public) THEN NULL
                    WHEN NOT public THEN now() ELSE published_at END,
                featured=featured AND coalesce(:public,public)
            WHERE id=:id AND owner_id=:actor RETURNING version,public
            """
            if key
            else """
            INSERT INTO prompts.prompt (id,owner_id,public,version,published_at)
            VALUES (:id,:actor,:public,1,CASE WHEN :public THEN now() END) RETURNING version,public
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

    def explore(
        self, featured: bool, query: str, actor: str | None
    ) -> list[Prompt]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    SELECT
                    + """
                WHERE p.version=v.version AND (public OR p.owner_id=:actor)
                  AND (NOT :featured OR p.featured)
                  AND (:query = '' OR strpos(lower(v.title), lower(:query)) > 0
                       OR EXISTS (
                           SELECT 1 FROM unnest(v.tags) AS tag
                           WHERE strpos(lower('#' || tag), lower(:query)) > 0
                       ))
                ORDER BY p.featured DESC, v.created_at DESC, p.id
            """
                ),
                {"featured": featured, "query": query, "actor": actor},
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

    def collections(self, actor: str) -> list[str]:
        with self.engine.connect() as db:
            return list(db.scalars(
                text("""
                    SELECT DISTINCT s.collection FROM prompts.saved s
                    JOIN prompts.prompt p ON p.id=s.prompt_id
                    WHERE s.account_id=:actor AND s.collection <> 'bookmarks'
                      AND (p.public OR p.owner_id=:actor)
                    ORDER BY s.collection
                """),
                {"actor": actor},
            ))

    def state(self, actor: str, key: UUID) -> LibraryState | None:
        with self.engine.connect() as db:
            row = db.execute(
                text("""
                    SELECT owner_id=:actor AS owned,
                        ARRAY(SELECT collection FROM prompts.saved
                              WHERE prompt_id=p.id AND account_id=:actor
                              ORDER BY collection) AS saved_in,
                        CASE WHEN public THEN (SELECT count(*) FROM prompts.star
                              WHERE prompt_id=p.id) ELSE 0 END AS stars,
                        public AND EXISTS(SELECT FROM prompts.star
                              WHERE prompt_id=p.id AND account_id=:actor) AS starred,
                        ARRAY(SELECT version FROM prompts.report
                              WHERE prompt_id=p.id AND account_id=:actor
                              ORDER BY version) AS reported_versions
                    FROM prompts.prompt p
                    WHERE p.id=:id AND (public OR owner_id=:actor)
                """),
                {"actor": actor, "id": key},
            ).first()
            if row is None:
                return None
            return LibraryState(
                row.owned, tuple(row.saved_in), row.stars, row.starred,
                tuple(row.reported_versions),
            )

    def star(self, actor: str, key: UUID, enabled: bool) -> bool:
        with self.engine.begin() as db:
            params = {"actor": actor, "id": key}
            if not db.scalar(
                text("SELECT public FROM prompts.prompt WHERE id=:id FOR SHARE"),
                params,
            ):
                return False
            statement = (
                "INSERT INTO prompts.star (prompt_id, account_id) "
                "VALUES (:id, :actor) ON CONFLICT DO NOTHING"
                if enabled else
                "DELETE FROM prompts.star WHERE prompt_id=:id AND account_id=:actor"
            )
            db.execute(text(statement), params)
            return True

    def report(self, actor: str, key: UUID, version: int, reason: str) -> bool:
        with self.engine.begin() as db:
            params = {"id": key, "actor": actor, "version": version, "reason": reason}
            if not db.scalar(
                text("""
                    SELECT p.public FROM prompts.prompt p
                    JOIN prompts.version v ON v.prompt_id=p.id
                    WHERE p.id=:id AND v.version=:version FOR SHARE OF p
                """),
                params,
            ):
                return False
            db.execute(
                text("""
                    INSERT INTO prompts.report (prompt_id, version, account_id, reason)
                    VALUES (:id, :version, :actor, :reason) ON CONFLICT DO NOTHING
                """),
                params,
            )
            return True

    def record_run(self, key: UUID) -> None:
        with self.engine.begin() as db:
            db.execute(text("""
                INSERT INTO prompts.public_runs (prompt_id, hour, runs)
                SELECT id, date_trunc('hour', now()), 1 FROM prompts.prompt
                WHERE id=:key AND public
                ON CONFLICT (prompt_id, hour) DO UPDATE
                SET runs=prompts.public_runs.runs+1
            """), {"key": key})

    def identify(self, actor: str, handle: str) -> None:
        with self.engine.begin() as db:
            db.execute(text("""
                INSERT INTO prompts.creator VALUES (:actor, :handle)
                ON CONFLICT (owner_id) DO UPDATE SET handle=excluded.handle
                WHERE prompts.creator.handle IS DISTINCT FROM excluded.handle
            """), {"actor": actor, "handle": handle})

    def discover(
        self, actor: str, query: str, rank: Ranking, category: str,
        creator: str, hits: list[tuple[UUID, int]],
    ) -> list[DiscoveryItem]:
        order = {
            "relevance": "h.position ASC NULLS LAST",
            "trending": "trending DESC",
            "starred": "stars DESC",
            "executed": "runs DESC",
            "recent": "p.published_at DESC NULLS LAST",
            "featured": "p.published_at DESC NULLS LAST",
        }[rank]
        if rank not in ("recent", "featured"):
            order += ", p.published_at DESC NULLS LAST"
        # Recheck both the revision and permissions in the statement returning cards.
        with self.engine.connect() as db:
            rows = db.execute(text("""
                WITH hits AS (
                    SELECT * FROM unnest(CAST(:ids AS uuid[]), CAST(:versions AS bigint[]))
                        WITH ORDINALITY AS hit(id, version, position)
                ), stars AS (
                    SELECT prompt_id, count(*) AS total,
                        count(*) FILTER (WHERE created_at >= now()-interval '7 days') AS recent
                    FROM prompts.star GROUP BY prompt_id
                ), activity AS (
                    SELECT prompt_id, sum(runs) AS total,
                        sum(runs) FILTER (WHERE hour > date_trunc('hour', now())-interval '7 days') AS recent
                    FROM prompts.public_runs GROUP BY prompt_id
                )
                SELECT p.id, p.version, v.title, p.public, v.tags, c.handle AS creator,
                    v.category, coalesce(s.total,0) AS stars, coalesce(a.total,0)::bigint AS runs,
                    (coalesce(s.recent,0)+coalesce(a.recent,0))::bigint AS trending
                FROM prompts.prompt p
                JOIN prompts.version v ON (p.id,p.version)=(v.prompt_id,v.version)
                LEFT JOIN prompts.creator c USING (owner_id)
                LEFT JOIN hits h ON (p.id,p.version)=(h.id,h.version)
                LEFT JOIN stars s ON s.prompt_id=p.id
                LEFT JOIN activity a ON a.prompt_id=p.id
                WHERE (p.public OR (:mine AND p.owner_id=:actor))
                    AND (NOT :featured OR p.featured)
                    AND (:category='' OR v.category=:category)
                    AND (:creator='' OR c.handle=:creator)
                    AND (:query='' OR h.id IS NOT NULL
                        OR strpos(lower(v.title),lower(:query))>0
                        OR strpos(lower(v.body),lower(:query))>0
                        OR strpos(lower(v.category),lower(:query))>0
                        OR strpos(lower(c.handle),lower(:query))>0
                        OR EXISTS (SELECT FROM unnest(v.tags) tag
                                   WHERE strpos(lower('#'||tag),lower(:query))>0))
                ORDER BY """ + order + ", p.id"),
                {
                    "ids": [key for key, _ in hits],
                    "versions": [version for _, version in hits],
                    "actor": actor, "query": query, "category": category,
                    "creator": creator, "mine": rank == "relevance",
                    "featured": rank == "featured",
                },
            )
            return [DiscoveryItem(**row) for row in rows.mappings()]

    def categories(self) -> tuple[str, ...]:
        with self.engine.connect() as db:
            return tuple(db.scalars(text("""
                SELECT DISTINCT v.category FROM prompts.prompt p
                JOIN prompts.version v ON (v.prompt_id,v.version)=(p.id,p.version)
                WHERE p.public AND v.category IS NOT NULL ORDER BY v.category
            """)))
