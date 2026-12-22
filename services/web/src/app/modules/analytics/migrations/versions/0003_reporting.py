"""Metadata-only reporting and live balance projection."""

from alembic import op

revision = "0003_reporting"
down_revision = "d0a71e7293bc"


def upgrade() -> None:
    op.execute("""
        CREATE SCHEMA credits;
        CREATE TABLE credits.balance (
            account_id text PRIMARY KEY,
            amount numeric NOT NULL DEFAULT 0
        );
        CREATE SCHEMA analytics;
        CREATE TABLE analytics.event (
            id uuid PRIMARY KEY,
            occurred_at timestamptz NOT NULL,
            event_type text NOT NULL,
            metadata jsonb NOT NULL
        );
        CREATE VIEW analytics.balances AS SELECT account_id, amount FROM credits.balance;
        CREATE MATERIALIZED VIEW analytics.activity AS
            SELECT date_trunc('day', occurred_at, 'UTC') AS day, event_type,
                   metadata->>'actor' AS actor, metadata->>'category' AS category,
                   count(*) AS total
            FROM analytics.event GROUP BY 1,2,3,4;
        CREATE UNIQUE INDEX activity_key ON analytics.activity
            (day, event_type, actor, category) NULLS NOT DISTINCT
    """)


def downgrade() -> None:
    op.execute("""
        DROP MATERIALIZED VIEW analytics.activity;
        DROP VIEW analytics.balances;
        DROP TABLE analytics.event, credits.balance;
        DROP SCHEMA analytics;
        DROP SCHEMA credits
    """)
