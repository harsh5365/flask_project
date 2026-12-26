"""Store the last successful model listing for each provider."""

from alembic import op

revision = "a66c51a58a81"
down_revision = "cb2f2f06a297"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE execution.model_catalog (
            provider text PRIMARY KEY,
            models text[] NOT NULL CHECK (cardinality(models) > 0),
            source text NOT NULL,
            checked_at timestamptz NOT NULL DEFAULT now()
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE execution.model_catalog")
