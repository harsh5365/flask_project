"""Credit policy and signup ledger."""

from alembic import op

revision = "504642163f30"
down_revision = "a66c51a58a81"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE credits.policy (
            singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
            signup bigint NOT NULL DEFAULT 0 CHECK (signup >= 0),
            rate bigint NOT NULL DEFAULT 0 CHECK (rate >= 0),
            cap bigint NOT NULL DEFAULT 0 CHECK (cap >= 0),
            period text NOT NULL DEFAULT 'lifetime' CHECK (period IN ('monthly','lifetime'))
        );
        INSERT INTO credits.policy DEFAULT VALUES;
        CREATE TABLE credits.signup (
            account_id text PRIMARY KEY,
            amount bigint NOT NULL CHECK (amount > 0),
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX grant_history ON credits.admin_grant(account_id, created_at);
        CREATE INDEX charge_history ON credits.run_charge(account_id, created_at);
        CREATE VIEW credits.ledger AS
            SELECT account_id, created_at, 'signup' AS kind, amount::numeric AS amount, NULL::uuid AS reference FROM credits.signup
            UNION ALL SELECT account_id, created_at, 'grant', amount, id FROM credits.admin_grant
            UNION ALL SELECT account_id, created_at, 'reservation', -reserved_usd*credits_per_usd, run_id FROM credits.run_charge
            UNION ALL SELECT account_id, settled_at, 'settlement', (reserved_usd-charged_usd)*credits_per_usd, run_id
                FROM credits.run_charge WHERE settled_at IS NOT NULL;
    """)


def downgrade() -> None:
    op.execute("""
        DROP VIEW credits.ledger;
        DROP INDEX credits.grant_history, credits.charge_history;
        DROP TABLE credits.signup, credits.policy;
    """)
