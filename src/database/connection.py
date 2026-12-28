"""SQLAlchemy + psycopg 3 connection management for RetailPulse AI."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from src.config.database_config import DatabaseConfig
from src.utils.logging_config import get_logger

logger = get_logger("database.connection")


def create_db_engine(
    config: DatabaseConfig, *, echo: bool = False, pool_pre_ping: bool = True
) -> Engine:
    """Create a SQLAlchemy Engine for PostgreSQL using psycopg 3."""
    logger.info(
        "Creating PostgreSQL engine",
        extra={"context": {"target": config.masked_url}},
    )
    return create_engine(
        config.sqlalchemy_url,
        echo=echo,
        pool_pre_ping=pool_pre_ping,
        future=True,
    )


def test_connection(engine: Engine) -> dict[str, str]:
    """Verify live PostgreSQL connectivity and return server version metadata."""
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version();")).scalar_one()
        current_db = conn.execute(text("SELECT current_database();")).scalar_one()
    logger.info(
        "PostgreSQL connection verified",
        extra={"context": {"database": current_db}},
    )
    return {"database": str(current_db), "server_version": str(version)}


@contextmanager
def managed_transaction(engine: Engine) -> Iterator[Connection]:
    """Provide a transactional SQLAlchemy connection with automatic commit/rollback."""
    with engine.begin() as conn:
        yield conn


def dispose_engine(engine: Engine) -> None:
    """Cleanly dispose all pooled connections."""
    engine.dispose()
    logger.info("Disposed PostgreSQL engine")
