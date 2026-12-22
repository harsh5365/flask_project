"""Public prompt stars and private, revision-specific reports."""

from alembic import op

revision = "e876928caed4"
down_revision = "a14ed686e14a"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE prompts.star (
            prompt_id uuid REFERENCES prompts.prompt,
            account_id text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (prompt_id, account_id)
        );
        CREATE TABLE prompts.report (
            prompt_id uuid NOT NULL,
            version bigint NOT NULL,
            account_id text NOT NULL,
            reason text NOT NULL CHECK (length(reason) BETWEEN 1 AND 1000),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (prompt_id, account_id, version),
            FOREIGN KEY (prompt_id, version) REFERENCES prompts.version
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE prompts.report, prompts.star")
