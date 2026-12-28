"""Environment-based PostgreSQL configuration loader and validator."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

from dotenv import load_dotenv
from sqlalchemy.engine import URL

from src.config.cleaning_config import REPO_ROOT

PLACEHOLDER_VALUES = frozenset(
    {
        "your_db_user",
        "your_db_password",
        "your_username",
        "your_password",
        "changeme",
        "",
    }
)


class DatabaseConfigError(ValueError):
    """Raised when required database configuration is missing or invalid."""


@dataclass(frozen=True)
class DatabaseConfig:
    """Validated PostgreSQL connection parameters (password excluded from repr)."""

    host: str
    port: int
    database: str
    user: str
    password: str

    def __repr__(self) -> str:
        return (
            f"DatabaseConfig(host={self.host!r}, port={self.port!r}, "
            f"database={self.database!r}, user={self.user!r}, password='***')"
        )

    @property
    def sqlalchemy_url(self) -> URL:
        """Build a SQLAlchemy URL using the psycopg (v3) dialect."""
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.database,
        )

    @property
    def masked_url(self) -> str:
        """Return a safe connection string without exposing the password."""
        return f"postgresql+psycopg://{self.user}:***@{self.host}:{self.port}/{self.database}"


def _pick(env: Mapping[str, str], *keys: str, default: Optional[str] = None) -> Optional[str]:
    for key in keys:
        val = env.get(key)
        if val is not None and val.strip() != "":
            return val.strip()
    return default


def load_database_config(
    *,
    env_file: Optional[Path] = None,
    environ: Optional[Mapping[str, str]] = None,
) -> DatabaseConfig:
    """Load and validate PostgreSQL configuration from ``.env`` / environment variables.

    Supports both ``POSTGRES_*`` (project default) and ``DB_*`` variable names.
    Never exposes password values in error messages.
    """
    if environ is None:
        target_env = env_file or (REPO_ROOT / ".env")
        if target_env.is_file():
            load_dotenv(dotenv_path=target_env, override=False)
        env_map: Mapping[str, str] = os.environ
    else:
        env_map = environ

    host = _pick(env_map, "POSTGRES_HOST", "DB_HOST", default="localhost")
    port_raw = _pick(env_map, "POSTGRES_PORT", "DB_PORT", default="5432")
    database = _pick(env_map, "POSTGRES_DB", "DB_NAME")
    user = _pick(env_map, "POSTGRES_USER", "DB_USER")
    password = _pick(env_map, "POSTGRES_PASSWORD", "DB_PASSWORD")

    missing = []
    if not database:
        missing.append("POSTGRES_DB (or DB_NAME)")
    if not user:
        missing.append("POSTGRES_USER (or DB_USER)")
    if not password:
        missing.append("POSTGRES_PASSWORD (or DB_PASSWORD)")
    if missing:
        raise DatabaseConfigError(
            "Missing required PostgreSQL configuration: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and configure local credentials."
        )

    assert database is not None and user is not None and password is not None
    if user.lower() in PLACEHOLDER_VALUES or password.lower() in PLACEHOLDER_VALUES:
        raise DatabaseConfigError(
            "Placeholder PostgreSQL credentials detected in environment/.env. "
            "Replace placeholder user/password values with your local PostgreSQL credentials."
        )

    try:
        port = int(port_raw or "5432")
    except ValueError as exc:
        raise DatabaseConfigError(f"Invalid POSTGRES_PORT value: {port_raw!r}") from exc
    if not (1 <= port <= 65535):
        raise DatabaseConfigError(f"POSTGRES_PORT out of range (1-65535): {port}")

    return DatabaseConfig(
        host=host or "localhost",
        port=port,
        database=database,
        user=user,
        password=password,
    )
