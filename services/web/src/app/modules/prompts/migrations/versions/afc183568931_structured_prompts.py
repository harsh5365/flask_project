"""Store ordered messages, tags and change notes per revision."""

from alembic import op

revision = "afc183568931"
down_revision = "0003_reporting"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE prompts.version
            ADD COLUMN messages jsonb,
            ADD COLUMN tags text[] NOT NULL DEFAULT '{}',
            ADD COLUMN note text;
        UPDATE prompts.version SET messages =
            jsonb_build_array(jsonb_build_object('role', 'user', 'content', body));
        ALTER TABLE prompts.version ALTER COLUMN messages SET NOT NULL;
        CREATE INDEX prompt_owner ON prompts.prompt(owner_id)
    """)


def downgrade() -> None:
    op.execute("""
        DROP INDEX prompts.prompt_owner;
        ALTER TABLE prompts.version DROP COLUMN messages, DROP COLUMN tags, DROP COLUMN note
    """)
