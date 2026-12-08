"""Unit tests for PostgreSQL and SQLite database engine configuration."""

from argus.core.database import create_db_engine, normalize_database_url


def test_normalize_database_url_converts_postgres_schemes() -> None:
    assert (
        normalize_database_url("postgres://user:pass@localhost:5432/argus")
        == "postgresql+psycopg://user:pass@localhost:5432/argus"
    )
    assert (
        normalize_database_url("postgresql://user:pass@localhost:5432/argus")
        == "postgresql+psycopg://user:pass@localhost:5432/argus"
    )
    assert (
        normalize_database_url("postgresql+psycopg://user:pass@localhost:5432/argus")
        == "postgresql+psycopg://user:pass@localhost:5432/argus"
    )
    assert normalize_database_url("sqlite:///./data/argus.db") == "sqlite:///./data/argus.db"


def test_create_db_engine_recognizes_postgresql_dialect() -> None:
    engine = create_db_engine("postgresql://argus:argus@localhost:5432/argus")
    assert engine.dialect.name == "postgresql"
    engine.dispose()
