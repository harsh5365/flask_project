from uuid import UUID, uuid4

from psycopg.types.json import Jsonb
from sqlalchemy import Engine, text

from app.modules.execution.entities import Run
from app.modules.execution.schemas import Submission
from app.modules.execution.settings import Settings

SAVE_SETTINGS = text("""
    INSERT INTO execution.prompt_settings (actor, prompt_id, settings) VALUES (:actor, :prompt, :settings)
    ON CONFLICT (actor, prompt_id) DO UPDATE SET settings=excluded.settings
""")
FIELDS = """
    r.id, r.prompt_id, r.version, r.inputs, r.settings, r.status,
    r.created_at, r.started_at, r.finished_at, r.output, r.input_tokens,
    r.output_tokens, r.estimated_usd::float, r.error,
    (extract(epoch FROM (r.finished_at - r.started_at))*1000)::bigint AS duration_ms
"""
VISIBLE = """
    FROM execution.run r JOIN prompts.prompt p ON p.id=r.prompt_id
    WHERE r.actor=:actor AND (p.public OR p.owner_id=:actor)
"""


def unpack(row: dict) -> Run:
    return Run(**{**row, "settings": Settings(**row["settings"])})


class SQLRunRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def keys(self, actor: str) -> dict[str, str]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    "SELECT provider, suffix FROM execution.provider_key WHERE actor=:actor"
                ),
                {"actor": actor},
            )
            return {provider: "••••" + suffix for provider, suffix in rows}

    def change_key(
        self, actor: str, provider: str, encrypted: bytes | None, suffix: str
    ) -> None:
        params = {"actor": actor, "provider": provider}
        with self.engine.begin() as db:
            if encrypted is None:
                db.execute(
                    text(
                        "DELETE FROM execution.provider_key WHERE actor=:actor AND provider=:provider"
                    ),
                    params,
                )
            else:
                db.execute(
                    text("""
                    INSERT INTO execution.provider_key (actor,provider,credential,suffix)
                    VALUES (:actor,:provider,:encrypted,:suffix)
                    ON CONFLICT (actor,provider) DO UPDATE
                    SET credential=excluded.credential, suffix=excluded.suffix
                """),
                    {**params, "encrypted": encrypted, "suffix": suffix},
                )
            db.execute(
                text("""
                UPDATE execution.run SET status='cancelled', credential=NULL, finished_at=now(),
                    error='Personal key changed before dispatch.'
                WHERE actor=:actor AND settings->>'provider'=:provider AND status='queued'
            """),
                params,
            )

    def enqueue(self, actor: str, request: Submission) -> UUID | None:
        key = uuid4()
        params = {
            "actor": actor,
            "id": key,
            "prompt": request.prompt_id,
            "version": request.version,
            "inputs": Jsonb(request.inputs),
            "settings": Jsonb(request.settings.model_dump()),
            "credential": None,
        }
        with self.engine.begin() as db:
            if request.settings.provider != "ollama":
                # Serialize enqueue with replacement/removal until the job is committed.
                params["credential"] = db.scalar(
                    text("""
                    SELECT credential FROM execution.provider_key
                    WHERE actor=:actor AND provider=:provider FOR SHARE
                """),
                    {"actor": actor, "provider": request.settings.provider},
                )
                if params["credential"] is None:
                    return None
            db.execute(SAVE_SETTINGS, params)
            db.execute(
                text("""
                INSERT INTO execution.run(id,actor,prompt_id,version,inputs,settings,credential)
                VALUES (:id,:actor,:prompt,:version,:inputs,:settings,:credential)
            """),
                params,
            )
        return key

    def save_preferences(self, actor: str, prompt: UUID, settings: Settings) -> None:
        with self.engine.begin() as db:
            db.execute(
                SAVE_SETTINGS,
                {
                    "actor": actor,
                    "prompt": prompt,
                    "settings": Jsonb(settings.model_dump()),
                },
            )

    def preferences(self, actor: str, prompt: UUID) -> Settings:
        with self.engine.connect() as db:
            saved = db.scalar(
                text("""
                SELECT settings FROM execution.prompt_settings WHERE actor=:actor AND prompt_id=:prompt
            """),
                {"actor": actor, "prompt": prompt},
            )
            return Settings(**(saved or {}))

    def history(self, actor: str, prompt: UUID | None, offset: int) -> list[Run]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(f"""
                SELECT {FIELDS} {VISIBLE}
                AND (CAST(:prompt AS uuid) IS NULL OR r.prompt_id=:prompt)
                ORDER BY r.created_at DESC, r.id DESC LIMIT 20 OFFSET :offset
            """),
                {"actor": actor, "prompt": prompt, "offset": offset},
            ).mappings()
            return [unpack(row) for row in rows]

    def get(self, actor: str, key: UUID) -> Run | None:
        with self.engine.connect() as db:
            row = (
                db.execute(
                    text(f"SELECT {FIELDS} {VISIBLE} AND r.id=:id"),
                    {"actor": actor, "id": key},
                )
                .mappings()
                .first()
            )
            return unpack(row) if row else None

    def delete(self, actor: str, key: UUID) -> bool:
        with self.engine.begin() as db:
            return bool(
                db.execute(
                    text("""
                DELETE FROM execution.run WHERE id=:id AND actor=:actor
                AND finished_at IS NOT NULL
            """),
                    {"actor": actor, "id": key},
                ).rowcount
            )

    def cancel(self, actor: str, key: UUID) -> bool:
        with self.engine.begin() as db:
            return bool(
                db.execute(
                    text("""
                UPDATE execution.run SET status='cancelled', finished_at=now(), credential=NULL
                WHERE id=:id AND actor=:actor AND finished_at IS NULL
            """),
                    {"actor": actor, "id": key},
                ).rowcount
            )

    def claim(self, key: UUID) -> tuple[str, Run, bytes | None] | None:
        with self.engine.begin() as db:
            row = (
                db.execute(
                    text(f"""
                UPDATE execution.run r SET status='running', started_at=now(), heartbeat=now()
                WHERE id=:id AND status='queued' RETURNING r.actor, r.credential, {FIELDS}
            """),
                    {"id": key},
                )
                .mappings()
                .first()
            )
            if not row:
                return None
            data = dict(row)
            credential = data.pop("credential")
            return data.pop("actor"), unpack(data), credential

    def save(self, run: Run) -> bool:
        with self.engine.begin() as db:
            return bool(
                db.execute(
                    text("""
                UPDATE execution.run SET output=:output, status=:status, error=:error,
                    input_tokens=:inputs, output_tokens=:outputs, estimated_usd=:cost,
                    heartbeat=now(), credential=NULL,
                    finished_at=CASE WHEN :status='running' THEN NULL ELSE now() END
                WHERE id=:id AND status='running'
            """),
                    {
                        "id": run.id,
                        "status": run.status,
                        "output": run.output,
                        "error": run.error,
                        "inputs": run.input_tokens,
                        "outputs": run.output_tokens,
                        "cost": run.settings.cost(
                            run.input_tokens, run.output_tokens, run.started_at
                        ),
                    },
                ).rowcount
            )

    def pending(self, retention_days: int) -> list[UUID]:
        with self.engine.begin() as db:
            # A stale claim may already have reached a billable provider.
            db.execute(
                text("""
                UPDATE execution.run SET status='failed', finished_at=now(), credential=NULL,
                    error='Worker interrupted. Submission may have reached the provider.'
                WHERE status='running' AND heartbeat < now()-interval '5 minutes'
            """)
            )
            db.execute(
                text("""
                DELETE FROM execution.run
                WHERE finished_at < now()-make_interval(days => :days)
            """),
                {"days": retention_days},
            )
            return list(
                db.scalars(
                    text("""
                UPDATE execution.run SET available_at=now()+interval '1 minute'
                WHERE id IN (
                    SELECT id FROM execution.run WHERE status='queued' AND available_at<=now()
                    ORDER BY created_at LIMIT 50 FOR UPDATE SKIP LOCKED
                ) RETURNING id
            """)
                )
            )
