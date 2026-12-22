"""Prompt references, featured prompts and credit administration."""

from alembic import op

revision = "a14ed686e14a"
down_revision = "30dd24be3ae1"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE prompts.prompt ADD COLUMN featured boolean NOT NULL DEFAULT false;
        CREATE TABLE prompts.saved (
            account_id text NOT NULL,
            collection text NOT NULL,
            prompt_id uuid NOT NULL REFERENCES prompts.prompt,
            PRIMARY KEY (account_id, collection, prompt_id)
        );
        CREATE TABLE credits.admin_grant (
            id uuid PRIMARY KEY,
            admin_id text NOT NULL,
            account_id text NOT NULL,
            amount bigint NOT NULL CHECK (amount > 0),
            created_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE credits.platform_model (
            model text PRIMARY KEY,
            enabled boolean NOT NULL
        )
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE credits.platform_model, credits.admin_grant, prompts.saved;
        ALTER TABLE prompts.prompt DROP COLUMN featured
    """)
