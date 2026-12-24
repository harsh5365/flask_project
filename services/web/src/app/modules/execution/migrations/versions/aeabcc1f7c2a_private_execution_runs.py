"""Private execution history and durable dispatch."""

from alembic import op

revision = "aeabcc1f7c2a"
down_revision = "4deb1adf1033"


def upgrade() -> None:
    op.execute("""
        CREATE SCHEMA execution;
        CREATE TABLE execution.preferences (
            actor text PRIMARY KEY,
            settings jsonb NOT NULL
        );
        CREATE TABLE execution.run (
            id uuid PRIMARY KEY,
            actor text NOT NULL,
            prompt_id uuid NOT NULL,
            version bigint NOT NULL,
            inputs jsonb NOT NULL,
            settings jsonb NOT NULL,
            credential bytea,
            status text NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued','running','completed','failed','cancelled')),
            created_at timestamptz NOT NULL DEFAULT now(),
            available_at timestamptz NOT NULL DEFAULT now(),
            started_at timestamptz,
            heartbeat timestamptz,
            finished_at timestamptz,
            output text NOT NULL DEFAULT '',
            input_tokens integer,
            output_tokens integer,
            estimated_usd numeric(16,8),
            error text,
            FOREIGN KEY (prompt_id, version) REFERENCES prompts.version
        );
        CREATE INDEX history ON execution.run(actor, created_at DESC);
        CREATE INDEX pending ON execution.run(available_at) WHERE status='queued';
        CREATE INDEX expiry ON execution.run(finished_at);
    """)


def downgrade() -> None:
    op.execute("DROP TABLE execution.run, execution.preferences; DROP SCHEMA execution")
