"""Discovery categories, creator handles and aggregate public activity."""

from alembic import op

revision = "4deb1adf1033"
down_revision = "e876928caed4"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE prompts.version ADD COLUMN category text;
        ALTER TABLE prompts.prompt ADD COLUMN published_at timestamptz;
        UPDATE prompts.prompt p SET published_at = (
            SELECT min(j.occurred_at) FROM prompts.outbox j
            WHERE j.prompt_id=p.id AND j.queue='indexing'
              AND j.metadata->>'public'='true'
              AND j.version > coalesce((
                  SELECT max(h.version) FROM prompts.outbox h
                  WHERE h.prompt_id=p.id AND h.queue='indexing'
                    AND h.metadata->>'public'='false'
              ), 0)
        ) WHERE p.public;

        CREATE TABLE prompts.creator (
            owner_id text PRIMARY KEY,
            handle text NOT NULL
        );
        CREATE TABLE prompts.public_runs (
            prompt_id uuid REFERENCES prompts.prompt,
            hour timestamptz NOT NULL,
            runs bigint NOT NULL,
            PRIMARY KEY (prompt_id, hour)
        );

        -- Existing workers already emitted free-form categories with their revisions.
        UPDATE prompts.version v SET category=j.metadata->>'category'
        FROM prompts.outbox j
        WHERE (v.prompt_id,v.version)=(j.prompt_id,j.version)
          AND j.event_type='indexing.completed' AND j.queue='analytics';
    """)


def downgrade() -> None:
    op.execute("""
        DROP TABLE prompts.public_runs, prompts.creator;
        ALTER TABLE prompts.prompt DROP COLUMN published_at;
        ALTER TABLE prompts.version DROP COLUMN category
    """)
