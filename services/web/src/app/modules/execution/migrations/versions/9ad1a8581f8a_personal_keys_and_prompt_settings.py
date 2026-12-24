"""Personal provider keys and per-prompt preferences."""

from alembic import op

revision = "9ad1a8581f8a"
down_revision = "aeabcc1f7c2a"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE execution.provider_key (
            actor text NOT NULL,
            provider text NOT NULL,
            credential bytea NOT NULL,
            suffix varchar(4) NOT NULL,
            PRIMARY KEY (actor, provider)
        );
        CREATE TABLE execution.prompt_settings (
            actor text NOT NULL,
            prompt_id uuid NOT NULL REFERENCES prompts.prompt,
            settings jsonb NOT NULL,
            PRIMARY KEY (actor, prompt_id)
        );
        INSERT INTO execution.prompt_settings
        SELECT DISTINCT ON (actor, prompt_id) actor, prompt_id, settings
        FROM execution.run ORDER BY actor, prompt_id, created_at DESC;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE execution.prompt_settings, execution.provider_key")
