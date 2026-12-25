"""Reserve and settle platform usage independently of private history."""

from alembic import op

revision = "cb2f2f06a297"
down_revision = "9ad1a8581f8a"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE execution.run ADD COLUMN cancel_requested boolean NOT NULL DEFAULT false;
        CREATE TABLE credits.run_charge (
            run_id uuid PRIMARY KEY,
            account_id text NOT NULL REFERENCES credits.balance,
            reserved_usd numeric NOT NULL CHECK (reserved_usd > 0),
            credits_per_usd numeric NOT NULL CHECK (credits_per_usd > 0),
            charged_usd numeric CHECK (charged_usd BETWEEN 0 AND reserved_usd),
            created_at timestamptz NOT NULL DEFAULT now(),
            settled_at timestamptz,
            CHECK ((settled_at IS NULL) = (charged_usd IS NULL))
        )
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE credits.run_charge;
        ALTER TABLE execution.run DROP COLUMN cancel_requested
    """)
