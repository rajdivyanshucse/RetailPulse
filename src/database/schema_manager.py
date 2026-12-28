"""Execute version-controlled SQL schema scripts in deterministic order."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.engine import Engine

from src.config.cleaning_config import REPO_ROOT
from src.utils.logging_config import get_logger

logger = get_logger("database.schema_manager")

DEFAULT_SCHEMA_DIR = REPO_ROOT / "sql" / "schema"


def discover_schema_scripts(schema_dir: Path = DEFAULT_SCHEMA_DIR) -> list[Path]:
    """Return sorted ``*.sql`` files in ``schema_dir``."""
    directory = Path(schema_dir)
    if not directory.is_dir():
        raise FileNotFoundError(f"SQL schema directory not found: {directory}")
    scripts = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() == ".sql")
    if not scripts:
        raise FileNotFoundError(f"No SQL schema scripts found in {directory}")
    return scripts


def apply_schemas(
    engine: Engine, *, schema_dir: Path = DEFAULT_SCHEMA_DIR
) -> list[str]:
    """Execute all SQL DDL scripts atomically in filename order."""
    scripts = discover_schema_scripts(schema_dir)
    executed: list[str] = []

    with engine.begin() as conn:
        raw_conn = conn.connection
        with raw_conn.cursor() as cur:
            for script in scripts:
                sql_text = script.read_text(encoding="utf-8")
                cur.execute(sql_text)
                executed.append(script.name)
                logger.info(
                    "Executed SQL schema script",
                    extra={"context": {"script": script.name}},
                )

    return executed
