"""Database engine and session setup for the tasks module."""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker


def create_database(database_url: str) -> tuple[Engine, sessionmaker[Session]]:
    """Create the database engine and session factory for the tasks module."""
    backend = make_url(database_url).get_backend_name()
    connect_args = {"check_same_thread": False} if backend == "sqlite" else {}
    engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
    return engine, sessionmaker(bind=engine)
