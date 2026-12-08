"""SQLAlchemy database engine and session management."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Declarative base for all SQLAlchemy ORM models."""


def normalize_database_url(database_url: str) -> str:
    """Normalize PostgreSQL URLs to use the psycopg3 SQLAlchemy driver."""
    if database_url.startswith("postgres://"):
        return "postgresql+psycopg://" + database_url.removeprefix("postgres://")
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_url.removeprefix("postgresql://")
    return database_url


def create_db_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine for PostgreSQL or SQLite."""
    normalized = normalize_database_url(database_url)
    if normalized.startswith("sqlite:///"):
        raw_path = normalized.removeprefix("sqlite:///")
        if raw_path != ":memory:":
            Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
        return create_engine(
            normalized,
            connect_args={"check_same_thread": False},
            future=True,
        )
    return create_engine(normalized, pool_pre_ping=True, future=True)


def init_db(engine: Engine) -> None:
    """Create all database tables idempotently."""
    from argus.models import tables  # noqa: F401

    Base.metadata.create_all(bind=engine)


def check_db_ready(engine: Engine) -> bool:
    """Return True if the database responds to a lightweight SELECT 1."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a configured sessionmaker."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db_session(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Yield a database session and ensure closure."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
