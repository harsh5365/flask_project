"""Shared PostgreSQL connection settings for the API, migrations and workers."""

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker


def database_url(value: str | None = None) -> str:
    url = make_url(
        value
        or os.getenv(
            "TASKS_DATABASE_URL", "postgresql+psycopg://tasks@127.0.0.1:5432/tasks"
        )
    )
    if url.get_backend_name() != "postgresql":
        raise ValueError("TASKS_DATABASE_URL must use PostgreSQL")
    return url.set(drivername="postgresql+psycopg").render_as_string(
        hide_password=False
    )


def create_database(url: str | None = None) -> tuple[Engine, sessionmaker[Session]]:
    engine = create_engine(database_url(url), pool_pre_ping=True)
    return engine, sessionmaker(bind=engine)
