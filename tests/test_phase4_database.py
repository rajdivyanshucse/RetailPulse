"""Phase 4 PostgreSQL database tests (unit tests + live PostgreSQL integration tests)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.config.cleaning_config import PIPELINE_ORDER, REPO_ROOT, TABLE_FILE_MAP
from src.config.database_config import (
    DatabaseConfig,
    DatabaseConfigError,
    load_database_config,
)
from src.database.csv_loader import count_csv_data_rows
from src.database.database_validator import write_database_reports
from src.database.schema_manager import DEFAULT_SCHEMA_DIR, discover_schema_scripts


def _live_postgres_available() -> tuple[bool, str]:
    """Check whether valid non-placeholder DB config and live PostgreSQL exist."""
    try:
        cfg = load_database_config()
    except DatabaseConfigError as exc:
        return False, str(exc)

    try:
        from src.database.connection import create_db_engine, dispose_engine, test_connection

        engine = create_db_engine(cfg)
        try:
            test_connection(engine)
            return True, ""
        finally:
            dispose_engine(engine)
    except Exception as exc:
        return False, f"PostgreSQL connection unavailable: {type(exc).__name__}"


_PG_AVAILABLE, _PG_SKIP_REASON = _live_postgres_available()


class TestDatabaseConfigAndSchemas(unittest.TestCase):
    """Offline unit tests that never require a live PostgreSQL password."""

    def test_valid_config_and_password_masking(self) -> None:
        env = {
            "POSTGRES_HOST": "localhost",
            "POSTGRES_PORT": "5432",
            "POSTGRES_DB": "retailpulse_ai",
            "POSTGRES_USER": "analyst",
            "POSTGRES_PASSWORD": "super_secret_value_123",
        }
        cfg = load_database_config(environ=env)
        self.assertEqual(cfg.host, "localhost")
        self.assertEqual(cfg.port, 5432)
        self.assertEqual(cfg.database, "retailpulse_ai")
        self.assertNotIn("super_secret_value_123", repr(cfg))
        self.assertNotIn("super_secret_value_123", cfg.masked_url)
        self.assertEqual(cfg.sqlalchemy_url.drivername, "postgresql+psycopg")

    def test_db_prefix_fallback_and_missing_fields_error(self) -> None:
        env = {
            "DB_HOST": "127.0.0.1",
            "DB_PORT": "5432",
            "DB_NAME": "retailpulse",
            "DB_USER": "dev_user",
            "DB_PASSWORD": "dev_password_real",
        }
        cfg = load_database_config(environ=env)
        self.assertEqual(cfg.database, "retailpulse")

        with self.assertRaises(DatabaseConfigError):
            load_database_config(environ={"POSTGRES_HOST": "localhost"})

    def test_placeholder_credentials_rejected(self) -> None:
        env = {
            "POSTGRES_HOST": "localhost",
            "POSTGRES_PORT": "5432",
            "POSTGRES_DB": "retailpulse_ai",
            "POSTGRES_USER": "your_db_user",
            "POSTGRES_PASSWORD": "your_db_password",
        }
        with self.assertRaises(DatabaseConfigError):
            load_database_config(environ=env)

    def test_invalid_port_rejected(self) -> None:
        env = {
            "POSTGRES_HOST": "localhost",
            "POSTGRES_PORT": "99999",
            "POSTGRES_DB": "retailpulse_ai",
            "POSTGRES_USER": "u",
            "POSTGRES_PASSWORD": "p",
        }
        with self.assertRaises(DatabaseConfigError):
            load_database_config(environ=env)

    def test_sql_schema_scripts_exist_and_ordered(self) -> None:
        scripts = discover_schema_scripts(DEFAULT_SCHEMA_DIR)
        self.assertEqual(
            [s.name for s in scripts],
            [
                "01_create_schemas.sql",
                "02_create_staging_tables.sql",
                "03_create_analytics_tables.sql",
                "04_create_indexes.sql",
                "05_create_constraints.sql",
            ],
        )
        all_sql = "\n".join(s.read_text(encoding="utf-8") for s in scripts)
        for tname in PIPELINE_ORDER:
            self.assertIn(f"staging.{tname}", all_sql)
            self.assertIn(f"analytics.{tname}", all_sql)
        self.assertIn("PRIMARY KEY (review_id, order_id)", all_sql)
        self.assertIn("PRIMARY KEY (order_id, order_item_id)", all_sql)
        self.assertIn("PRIMARY KEY (order_id, payment_sequential)", all_sql)
        self.assertIn("NUMERIC(12, 2)", all_sql)
        self.assertIn("VARCHAR(5)", all_sql)

    def test_csv_row_counter_and_report_writer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sample = tmp_dir / "sample.csv"
            sample.write_text("id,val\n1,a\n2,b\n", encoding="utf-8")
            self.assertEqual(count_csv_data_rows(sample), 2)

            report = {
                "phase": "Phase 4",
                "generated_at_utc": "2026-12-28T00:00:00+00:00",
                "overall_status": "PASS",
                "tables": {
                    t: {
                        "clean_csv": TABLE_FILE_MAP[t][1],
                        "csv_rows": 10,
                        "staging_rows": 10,
                        "analytics_rows": 10,
                    }
                    for t in PIPELINE_ORDER
                },
                "primary_keys": ["pk_orders"],
                "foreign_keys": ["fk_orders_customer"],
                "zip_leading_zeros": {},
                "preserved_anomalies": {"orders_chronology_inversions": 1382},
                "validation_checks": [
                    {"check": "row_count.orders", "status": "PASS", "passed": True, "detail": "ok"}
                ],
            }
            j_path, m_path = write_database_reports(
                report,
                json_path=tmp_dir / "val.json",
                md_path=tmp_dir / "val.md",
            )
            self.assertTrue(j_path.is_file() and m_path.is_file())

    def test_transaction_rollback_propagates_on_load_error(self) -> None:
        from src.database.csv_loader import load_cleaned_csvs_to_postgres

        with tempfile.TemporaryDirectory() as tmp:
            proc_dir = Path(tmp)
            # Only create 1 of 9 files -> must fail before committing anything
            (proc_dir / TABLE_FILE_MAP["product_category_translation"][1]).write_text(
                "product_category_name,product_category_name_english\na,b\n",
                encoding="utf-8",
            )
            fake_engine = MagicMock()
            with self.assertRaises(FileNotFoundError):
                load_cleaned_csvs_to_postgres(fake_engine, processed_dir=proc_dir)
            fake_engine.begin.assert_not_called()


@unittest.skipUnless(_PG_AVAILABLE, f"Live PostgreSQL unavailable: {_PG_SKIP_REASON}")
class TestLivePostgreSQLIntegration(unittest.TestCase):
    """Live PostgreSQL integration tests (skipped when local DB/.env is not configured)."""

    def test_live_pipeline_and_idempotent_rerun(self) -> None:
        from src.database.database_pipeline import execute_database_pipeline

        report_1 = execute_database_pipeline(write_reports=False)
        self.assertEqual(report_1["overall_status"], "PASS")
        report_2 = execute_database_pipeline(write_reports=True)
        self.assertEqual(report_2["overall_status"], "PASS")
        self.assertEqual(report_1["tables"], report_2["tables"])


if __name__ == "__main__":
    unittest.main()
