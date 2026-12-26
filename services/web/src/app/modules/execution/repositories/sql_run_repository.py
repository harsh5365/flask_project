from decimal import Decimal
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb
from sqlalchemy import Connection, Engine, text

from app.modules.credits import limits
from app.modules.execution.entities import Run
from app.modules.execution.repositories.charges import (
    eligible,
    exceeds_cap,
    reserve,
    settle,
)
from app.modules.execution.schemas import Submission
from app.modules.execution.settings import Settings

SAVE_SETTINGS = text("""
    INSERT INTO execution.prompt_settings (actor, prompt_id, settings) VALUES (:actor, :prompt, :settings)
    ON CONFLICT (actor, prompt_id) DO UPDATE SET settings=excluded.settings
""")
FIELDS = """
    r.id, r.prompt_id, r.version, r.inputs, r.settings, r.status,
    r.created_at, r.started_at, r.finished_at, r.output, r.input_tokens,
    r.output_tokens, r.estimated_usd::float, r.error, r.cancel_requested,
    (extract(epoch FROM (r.finished_at - r.started_at))*1000)::bigint AS duration_ms
"""
READ_FIELDS = (
    FIELDS
    + """
    , (c.reserved_usd*c.credits_per_usd)::float AS reserved_credits
    , (c.charged_usd*c.credits_per_usd)::float AS charged_credits
    , ((c.reserved_usd-c.charged_usd)*c.credits_per_usd)::float AS refunded_credits
"""
)
BALANCE = text("SELECT amount FROM credits.balance WHERE account_id=:actor")
VISIBLE = """
    FROM execution.run r JOIN prompts.prompt p ON p.id=r.prompt_id
    LEFT JOIN credits.run_charge c ON c.run_id=r.id AND c.account_id=r.actor
    WHERE r.actor=:actor AND (p.public OR p.owner_id=:actor)
"""


def unpack(row: dict) -> Run:
    return Run(**{**row, "settings": Settings(**row["settings"])})


class SQLRunRepository:
    def __init__(self, engine: Engine, rate: int | None = None, cap: int | None = None):
        self.rate = rate
        self.cap = cap
        self.engine = engine

    def _limits(self, db: Connection) -> tuple[int, int, str]:
        if self.rate is not None and self.cap is not None:
            return self.rate, self.cap, "lifetime"
        return limits(db)

    def catalog(self) -> dict[str, dict]:
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    "SELECT provider, models, source, checked_at FROM execution.model_catalog"
                )
            )
            return {row.provider: dict(row._mapping) for row in rows}

    def replace_catalog(self, provider: str, models: list[str], source: str) -> None:
        with self.engine.begin() as db:
            db.execute(
                text("""
                INSERT INTO execution.model_catalog (provider, models, source)
                VALUES (:provider, :models, :source)
                ON CONFLICT (provider) DO UPDATE SET
                    models=excluded.models, source=excluded.source, checked_at=now()
            """),
                dict(provider=provider, models=models, source=source),
            )

    def funding(self, actor: str) -> tuple[Decimal, list[str]]:
        with self.engine.connect() as db:
            rate, cap, _ = self._limits(db)
            balance = db.scalar(BALANCE, {"actor": actor}) or Decimal(0)
            models = (
                list(
                    db.scalars(
                        text("SELECT model FROM credits.platform_model WHERE enabled")
                    )
                )
                if rate > 0 and cap > 0
                else []
            )
            return balance, models

    def quote(
        self, actor: str, model: str, estimate: Decimal
    ) -> tuple[Decimal, Decimal, str | None]:
        with self.engine.connect() as db:
            rate, cap, period = self._limits(db)
            if rate <= 0 or cap <= 0 or not eligible(db, model):
                raise ValueError("Platform funding unavailable for this model.")
            balance = db.scalar(BALANCE, {"actor": actor}) or Decimal(0)
            amount = estimate * rate
            error = None
            if exceeds_cap(db, estimate, cap, period):
                error = "Platform spending cap reached."
            elif amount > balance:
                error = "Insufficient platform credits."
            return balance, amount, error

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
                WHERE actor=:actor AND settings->>'provider'=:provider AND status='queued' AND credential IS NOT NULL
            """),
                params,
            )

    def enqueue(
        self, actor: str, request: Submission, estimate: Decimal | None = None
    ) -> UUID | None:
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
            if request.settings.funding == "platform":
                rate, cap, period = self._limits(db)
                if (
                    not estimate
                    or rate <= 0
                    or cap <= 0
                    or not eligible(db, request.settings.model)
                ):
                    raise ValueError("Platform funding unavailable for this model.")
                reserve(db, key, actor, estimate, rate, cap, period)
            elif request.settings.provider != "ollama":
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
                SELECT {READ_FIELDS} {VISIBLE}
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
                    text(f"SELECT {READ_FIELDS} {VISIBLE} AND r.id=:id"),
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
            status = db.scalar(
                text("""
                UPDATE execution.run SET cancel_requested=true, credential=NULL,
                    status=CASE WHEN status='queued' THEN 'cancelled' ELSE status END,
                    finished_at=CASE WHEN status='queued' THEN now() END
                WHERE id=:id AND actor=:actor AND finished_at IS NULL RETURNING status
            """),
                {"actor": actor, "id": key},
            )
            if status == "cancelled":
                settle(db, key, None)
            return status is not None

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
            actor = data.pop("actor")
            run = unpack(data)
            if run.settings.funding == "platform" and not eligible(
                db, run.settings.model
            ):
                db.execute(
                    text(
                        "UPDATE execution.run SET status='failed', finished_at=now(), error='Model disabled.' WHERE id=:id"
                    ),
                    {"id": key},
                )
                settle(db, key, None)
                return None
            return actor, run, credential

    def save(self, run: Run) -> bool:
        with self.engine.begin() as db:
            cost = (
                run.settings.cost(
                    run.input_tokens or 0, run.output_tokens or 0, run.started_at
                )
                if run.input_tokens is not None
                or run.output_tokens is not None
                or run.settings.provider == "ollama"
                else None
            )
            row = db.execute(
                text("""
                UPDATE execution.run SET output=:output,
                    status=CASE WHEN cancel_requested THEN 'cancelled' ELSE :status END,
                    error=CASE WHEN NOT cancel_requested THEN :error END,
                    input_tokens=:inputs, output_tokens=:outputs, estimated_usd=:cost,
                    heartbeat=now(), credential=NULL,
                    finished_at=CASE WHEN :status!='running' OR cancel_requested THEN now() END
                WHERE id=:id AND status='running' RETURNING status,estimated_usd
            """),
                {
                    "id": run.id,
                    "status": run.status,
                    "output": run.output,
                    "error": run.error,
                    "inputs": run.input_tokens,
                    "outputs": run.output_tokens,
                    "cost": cost,
                },
            ).first()
            if not row:
                return False
            if row.status != "running" and run.settings.funding == "platform":
                settle(db, run.id, row.estimated_usd)
            return row.status != "cancelled"

    def pending(self, retention_days: int) -> list[UUID]:
        with self.engine.begin() as db:
            # A stale claim may already have reached a billable provider.
            stale = db.execute(
                text("""
                UPDATE execution.run SET status=CASE WHEN cancel_requested THEN 'cancelled' ELSE 'failed' END, finished_at=now(), credential=NULL,
                    error='Worker interrupted. Submission may have reached the provider.'
                WHERE status='running' AND heartbeat < now()-interval '5 minutes' RETURNING id, estimated_usd
            """)
            )
            for key, cost in stale:
                settle(db, key, cost)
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
