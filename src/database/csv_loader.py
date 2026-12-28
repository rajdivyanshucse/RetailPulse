"""Transactional PostgreSQL CSV loader using psycopg 3 COPY."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy.engine import Engine

from src.config.cleaning_config import PIPELINE_ORDER, PROCESSED_DIR, TABLE_FILE_MAP
from src.utils.logging_config import get_logger

logger = get_logger("database.csv_loader")


def count_csv_data_rows(csv_path: Path) -> int:
    """Count data rows in a CSV file using fast binary newline scanning (excluding header)."""
    with csv_path.open("rb") as fh:
        # Read header line first
        header = fh.readline()
        if not header:
            return 0
        count = 0
        for line in fh:
            if line.strip():
                count += 1
    return count


def load_cleaned_csvs_to_postgres(
    engine: Engine,
    *,
    processed_dir: Path = PROCESSED_DIR,
) -> dict[str, Any]:
    """Load all 9 cleaned CSVs into ``staging.*`` and populate ``analytics.*`` atomically.

    Any error rolls back the entire transaction so no partially loaded state persists.
    """
    proc_path = Path(processed_dir)
    csv_paths: dict[str, Path] = {}
    csv_row_counts: dict[str, int] = {}

    for tname in PIPELINE_ORDER:
        _, clean_filename = TABLE_FILE_MAP[tname]
        csv_path = proc_path / clean_filename
        if not csv_path.is_file():
            raise FileNotFoundError(f"Required cleaned CSV not found: {csv_path}")
        csv_paths[tname] = csv_path
        csv_row_counts[tname] = count_csv_data_rows(csv_path)

    staging_loaded: dict[str, int] = {}
    analytics_loaded: dict[str, int] = {}

    with engine.begin() as conn:
        raw_conn = conn.connection
        with raw_conn.cursor() as cur:
            # 1. Clear staging tables cleanly for idempotent reruns.
            for tname in reversed(PIPELINE_ORDER):
                cur.execute(f"TRUNCATE TABLE staging.{tname};")

            # 2. Stream each cleaned CSV directly into staging via psycopg COPY.
            for tname in PIPELINE_ORDER:
                csv_path = csv_paths[tname]
                copy_sql = (
                    f"COPY staging.{tname} FROM STDIN "
                    "WITH (FORMAT csv, HEADER true, NULL '', ENCODING 'UTF8')"
                )
                with csv_path.open("rb") as fh:
                    with cur.copy(copy_sql) as copy:
                        while chunk := fh.read(1024 * 1024):
                            copy.write(chunk)
                cur.execute(f"SELECT COUNT(*) FROM staging.{tname};")
                row_count = int(cur.fetchone()[0])
                staging_loaded[tname] = row_count
                logger.info(
                    "Loaded CSV into staging",
                    extra={"context": {"table": f"staging.{tname}", "rows": row_count}},
                )

            # 3. Atomically refresh analytics.* tables in dependency order.
            analytics_list = ", ".join(f"analytics.{t}" for t in reversed(PIPELINE_ORDER))
            cur.execute(f"TRUNCATE TABLE {analytics_list} RESTART IDENTITY CASCADE;")

            for tname in PIPELINE_ORDER:
                cur.execute(f"INSERT INTO analytics.{tname} SELECT * FROM staging.{tname};")
                cur.execute(f"SELECT COUNT(*) FROM analytics.{tname};")
                row_count = int(cur.fetchone()[0])
                analytics_loaded[tname] = row_count
                logger.info(
                    "Populated analytics table",
                    extra={"context": {"table": f"analytics.{tname}", "rows": row_count}},
                )

    return {
        "csv_row_counts": csv_row_counts,
        "staging_row_counts": staging_loaded,
        "analytics_row_counts": analytics_loaded,
    }
