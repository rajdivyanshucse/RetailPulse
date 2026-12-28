"""Single CLI entry point for Phase 4 PostgreSQL setup, loading, and validation.

Usage (Windows PowerShell):
    .\\.venv\\Scripts\\python.exe -m src.database.run_database_setup
"""

from __future__ import annotations

import json
import sys

from src.config.database_config import DatabaseConfigError
from src.database.database_pipeline import execute_database_pipeline
from src.utils.logging_config import configure_logging, get_logger


def main() -> int:
    configure_logging(level="INFO", log_filename="phase4_database.log")
    logger = get_logger("database.run_database_setup")
    try:
        report = execute_database_pipeline()
        summary = {
            "status": report["overall_status"],
            "target": report["connection"]["target"],
            "scripts_executed": report["scripts_executed"],
            "tables": report["tables"],
            "preserved_anomalies": report["preserved_anomalies"],
        }
        print(json.dumps(summary, indent=2))
        return 0
    except DatabaseConfigError as exc:
        logger.error("Database configuration error", extra={"context": {"error": str(exc)}})
        print(f"CONFIG ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("Phase 4 database setup failed")
        print(f"ERROR: Phase 4 database setup failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
