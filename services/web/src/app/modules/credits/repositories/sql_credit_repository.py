from decimal import Decimal

from sqlalchemy import Connection, Engine, text

from app.modules.credits.schemas import Policy


def limits(db: Connection) -> tuple[int, int, str]:
    row = db.execute(
        text("SELECT rate, cap, period FROM credits.policy FOR SHARE")
    ).one()
    return row.rate, row.cap, row.period


def committed(db: Connection, period: str) -> Decimal:
    # Each reservation and its final charge belong to the same UTC budget period.
    return db.scalar(
        text("""
        SELECT coalesce(sum(coalesce(charged_usd,reserved_usd)),0)
        FROM credits.run_charge
        WHERE :period='lifetime' OR created_at >= date_trunc('month',now(),'UTC')
    """),
        {"period": period},
    )


class SQLCreditRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def allocate(self, account: str) -> None:
        with self.engine.begin() as db:
            db.execute(
                text("""
                WITH granted AS (
                    INSERT INTO credits.signup(account_id, amount)
                    SELECT :account, signup FROM credits.policy WHERE signup > 0
                    ON CONFLICT DO NOTHING RETURNING account_id, amount
                )
                INSERT INTO credits.balance SELECT account_id, amount FROM granted
                ON CONFLICT (account_id) DO UPDATE
                SET amount=credits.balance.amount+excluded.amount
            """),
                {"account": account},
            )

    def wallet(self, account: str, offset: int) -> dict:
        with self.engine.connect() as db:
            rows = db.execute(
                text("""
                SELECT coalesce(b.amount,0) AS balance,
                    coalesce((SELECT sum(reserved_usd*credits_per_usd) FROM credits.run_charge
                        WHERE account_id=:account AND settled_at IS NULL),0) AS reserved,
                    l.created_at,l.kind,l.amount,l.reference
                FROM (SELECT :account AS account_id) a
                LEFT JOIN credits.balance b USING(account_id)
                LEFT JOIN (
                    SELECT * FROM credits.ledger WHERE account_id=:account
                    ORDER BY created_at DESC, reference, kind DESC LIMIT 21 OFFSET :offset
                ) l USING(account_id)
                ORDER BY l.created_at DESC, l.reference, l.kind DESC
            """),
                {"account": account, "offset": offset},
            ).all()
            return {
                "balance": str(rows[0].balance),
                "reserved": str(rows[0].reserved),
                "more": len(rows) > 20,
                "entries": [
                    {
                        "time": r.created_at,
                        "kind": r.kind,
                        "amount": str(r.amount),
                        "reference": r.reference,
                    }
                    for r in rows[:20]
                    if r.kind
                ],
            }

    def policy(self) -> dict:
        with self.engine.connect() as db:
            rate, cap, period = limits(db)
            return dict(
                rate=rate,
                cap=cap,
                period=period,
                signup=db.scalar(text("SELECT signup FROM credits.policy")),
                committed=str(committed(db, period)),
            )

    def configure(self, policy: Policy) -> None:
        with self.engine.begin() as db:
            db.execute(
                text(
                    "UPDATE credits.policy SET signup=:signup,rate=:rate,cap=:cap,period=:period"
                ),
                policy.model_dump(),
            )
