"""Retain retired task data outside the application schemas."""

from alembic import op

revision = "30dd24be3ae1"
down_revision = "afc183568931"


def upgrade() -> None:
    op.execute("CREATE SCHEMA task_archive")
    op.execute("ALTER TABLE public.tasks SET SCHEMA task_archive")


def downgrade() -> None:
    op.execute("ALTER TABLE task_archive.tasks SET SCHEMA public")
    op.execute("DROP SCHEMA task_archive")
