"""Prompt versions and durable outbox."""

from alembic import op

revision = "d0a71e7293bc"
down_revision = "0001_create_tasks"


def upgrade() -> None:
    op.execute("""
        CREATE SCHEMA prompts;
        CREATE TABLE prompts.prompt (
            id uuid PRIMARY KEY,
            owner_id text NOT NULL,
            public boolean NOT NULL DEFAULT false,
            version bigint NOT NULL CHECK (version > 0)
        );
        CREATE TABLE prompts.version (
            prompt_id uuid REFERENCES prompts.prompt,
            version bigint NOT NULL,
            title text NOT NULL,
            body text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (prompt_id, version)
        );
        CREATE TABLE prompts.outbox (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            prompt_id uuid NOT NULL,
            version bigint NOT NULL,
            queue text NOT NULL CHECK (queue IN ('indexing', 'analytics')),
            event_type text NOT NULL,
            metadata jsonb NOT NULL,
            occurred_at timestamptz NOT NULL DEFAULT now(),
            available_at timestamptz NOT NULL DEFAULT now(),
            attempts integer NOT NULL DEFAULT 0,
            finished_at timestamptz,
            FOREIGN KEY (prompt_id, version) REFERENCES prompts.version,
            UNIQUE (prompt_id, version, event_type, queue)
        );
        CREATE INDEX pending_jobs ON prompts.outbox (available_at) WHERE finished_at IS NULL
    """)


def downgrade() -> None:
    op.execute(
        "DROP TABLE prompts.outbox, prompts.version, prompts.prompt; DROP SCHEMA prompts"
    )
