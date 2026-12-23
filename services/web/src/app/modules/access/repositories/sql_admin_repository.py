from decimal import Decimal
from uuid import UUID

from sqlalchemy import Engine, text

from app.modules.access.activity import Activity


class SQLAdminRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def logs(self, limit: int) -> list[Activity]:
        with self.engine.connect() as db:
            rows = db.execute(text("""
                SELECT occurred_at, event_type, metadata->>'actor', metadata->>'category'
                FROM analytics.event ORDER BY occurred_at DESC, id DESC LIMIT :limit
            """), {"limit": limit})
            return [Activity(*row) for row in rows]

    def analytics(self) -> dict[str, int]:
        with self.engine.connect() as db:
            return dict(
                db.execute(
                    text("""
                SELECT event_type, count(*) FROM analytics.event GROUP BY event_type
            """)
                ).all()
            )

    def models(self) -> dict[str, bool]:
        with self.engine.connect() as db:
            return dict(
                db.execute(
                    text("SELECT model, enabled FROM credits.platform_model")
                ).all()
            )

    def set_model(self, model: str, enabled: bool) -> None:
        with self.engine.begin() as db:
            db.execute(
                text("""
                INSERT INTO credits.platform_model VALUES (:model,:enabled)
                ON CONFLICT (model) DO UPDATE SET enabled=excluded.enabled
            """),
                {"model": model, "enabled": enabled},
            )

    def grant(self, key: UUID, admin: str, account: str, amount: int) -> Decimal | None:
        params = {"key": key, "admin": admin, "account": account, "amount": amount}
        with self.engine.begin() as db:
            created = db.scalar(
                text("""
                INSERT INTO credits.admin_grant (id,admin_id,account_id,amount)
                VALUES (:key,:admin,:account,:amount)
                ON CONFLICT DO NOTHING RETURNING true
            """),
                params,
            )
            if not created:
                return db.scalar(
                    text("""
                    SELECT amount FROM credits.balance WHERE account_id=:account
                    AND EXISTS (SELECT 1 FROM credits.admin_grant
                        WHERE id=:key AND admin_id=:admin AND account_id=:account AND amount=:amount)
                """),
                    params,
                )
            return db.scalar(
                text("""
                INSERT INTO credits.balance VALUES (:account,:amount)
                ON CONFLICT (account_id) DO UPDATE
                SET amount=credits.balance.amount+excluded.amount RETURNING amount
            """),
                params,
            )
