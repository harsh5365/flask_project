from decimal import Decimal
from uuid import UUID

from sqlalchemy import Connection, text


def eligible(db: Connection, model: str) -> bool:
    return bool(
        db.scalar(
            text(
                "SELECT enabled FROM credits.platform_model WHERE model=:model FOR SHARE"
            ),
            {"model": model},
        )
    )


def exceeds_cap(db: Connection, estimate: Decimal, cap: int) -> bool:
    committed = db.scalar(
        text(
            "SELECT coalesce(sum(coalesce(charged_usd,reserved_usd)),0) FROM credits.run_charge"
        )
    )
    return committed + estimate > cap


def reserve(
    db: Connection, key: UUID, actor: str, estimate: Decimal, rate: int, cap: int
) -> None:
    # Serialize the global cap check across API processes before reading commitments.
    db.execute(text("SELECT pg_advisory_xact_lock(7319201)"))
    if exceeds_cap(db, estimate, cap):
        raise ValueError("Platform spending cap reached.")
    params = {
        "id": key,
        "actor": actor,
        "estimate": estimate,
        "rate": rate,
        "amount": estimate * rate,
    }
    if not db.execute(
        text("""
        UPDATE credits.balance SET amount=amount-:amount
        WHERE account_id=:actor AND amount>=:amount
    """),
        params,
    ).rowcount:
        raise ValueError("Insufficient platform credits.")
    db.execute(
        text("""
        INSERT INTO credits.run_charge(run_id,account_id,reserved_usd,credits_per_usd)
        VALUES (:id,:actor,:estimate,:rate)
    """),
        params,
    )


def settle(db: Connection, key: UUID, cost: Decimal | None) -> None:
    # A terminal transition refunds unused credit once, even on worker redelivery.
    db.execute(
        text("""
        WITH closed AS (
            UPDATE credits.run_charge
            SET charged_usd=least(reserved_usd,coalesce(:cost,0)), settled_at=now()
            WHERE run_id=:id AND settled_at IS NULL
            RETURNING account_id,(reserved_usd-charged_usd)*credits_per_usd AS refund
        )
        UPDATE credits.balance b SET amount=b.amount+c.refund
        FROM closed c WHERE b.account_id=c.account_id
    """),
        {"id": key, "cost": cost},
    )
