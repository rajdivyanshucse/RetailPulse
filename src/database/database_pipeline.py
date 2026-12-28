"""End-to-end Phase 4 PostgreSQL database setup, loading, and validation pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.config.cleaning_config import PROCESSED_DIR
from src.config.database_config import DatabaseConfig, load_database_config
from src.database.connection import create_db_engine, dispose_engine, test_connection
from src.database.csv_loader import load_cleaned_csvs_to_postgres
from src.database.database_validator import validate_database, write_database_reports
from src.database.schema_manager import DEFAULT_SCHEMA_DIR, apply_schemas
from src.utils.logging_config import get_logger

logger = get_logger("database.pipeline")


def execute_database_pipeline(
    *,
    config: DatabaseConfig | None = None,
    schema_dir: Path = DEFAULT_SCHEMA_DIR,
    processed_dir: Path = PROCESSED_DIR,
    write_reports: bool = True,
) -> dict[str, Any]:
    """Run schema creation, atomic CSV loading, and post-load validation."""
    cfg = config or load_database_config()
    engine = create_db_engine(cfg)
    try:
        conn_info = test_connection(engine)
        scripts = apply_schemas(engine, schema_dir=schema_dir)
        load_summary = load_cleaned_csvs_to_postgres(engine, processed_dir=processed_dir)
        report = validate_database(engine, load_summary)
        report["connection"] = {
            "target": cfg.masked_url,
            "database": conn_info["database"],
            "server_version": conn_info["server_version"],
        }
        report["scripts_executed"] = scripts

        if write_reports:
            write_database_reports(report)

        if report["overall_status"] != "PASS":
            failed = [c["check"] for c in report["validation_checks"] if not c["passed"]]
            raise RuntimeError(f"Database validation failed: {failed}")

        logger.info("Phase 4 PostgreSQL pipeline completed successfully")
        return report
    finally:
        dispose_engine(engine)
