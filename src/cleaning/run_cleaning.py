"""Single reproducible entry point for Phase 3 data cleaning & preprocessing.

Usage (Windows PowerShell):
    .\\.venv\\Scripts\\python.exe -m src.cleaning.run_cleaning
"""

from __future__ import annotations

import json
import sys

from src.cleaning.cleaning_pipeline import execute_cleaning_pipeline
from src.config.cleaning_config import (
    CLEANING_AUDIT_JSON,
    CLEANING_AUDIT_REPORT_MD,
    CLEANING_DECISIONS_MD,
)
from src.utils.logging_config import configure_logging, get_logger
from src.validation.cleaning_audit import (
    write_cleaning_audit_json,
    write_cleaning_audit_report_md,
    write_cleaning_decisions_md,
)


def main() -> int:
    configure_logging(level="INFO", log_filename="phase3_cleaning.log")
    logger = get_logger("cleaning.run_cleaning")
    try:
        _, audit_payload = execute_cleaning_pipeline()
        write_cleaning_audit_json(audit_payload, CLEANING_AUDIT_JSON)
        write_cleaning_audit_report_md(audit_payload, CLEANING_AUDIT_REPORT_MD)
        write_cleaning_decisions_md(audit_payload, CLEANING_DECISIONS_MD)

        checks = audit_payload["validation_checks"]
        summary = {
            "status": audit_payload["overall_status"],
            "raw_immutability_verified": audit_payload["raw_immutability_verified"],
            "tables": {
                t: {
                    "rows_before": v["rows_before"],
                    "rows_after": v["rows_after"],
                    "rows_removed": v["rows_removed"],
                }
                for t, v in audit_payload["tables"].items()
            },
            "validation_summary": {
                "pass": sum(1 for c in checks if c["status"] == "PASS"),
                "warn": sum(1 for c in checks if c["status"] == "WARN"),
                "fail": sum(1 for c in checks if c["status"] == "FAIL"),
            },
            "audit_reports": [
                str(CLEANING_AUDIT_JSON.name),
                str(CLEANING_AUDIT_REPORT_MD.name),
                str(CLEANING_DECISIONS_MD.name),
            ],
        }
        logger.info("Phase 3 cleaning completed successfully")
        print(json.dumps(summary, indent=2))
        return 0
    except Exception as exc:
        logger.exception("Phase 3 cleaning pipeline failed", extra={"context": {"error": str(exc)}})
        print(f"ERROR: Phase 3 cleaning failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
