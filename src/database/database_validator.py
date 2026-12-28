"""Post-load PostgreSQL validation and report generation."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config.cleaning_config import PIPELINE_ORDER, REPORTS_DIR, TABLE_FILE_MAP
from src.utils.logging_config import get_logger

logger = get_logger("database.validator")

DATABASE_VALIDATION_JSON = REPORTS_DIR / "database_validation_report.json"
DATABASE_INTEGRATION_MD = REPORTS_DIR / "database_integration_report.md"

ZIP_CHECK_COLUMNS = (
    ("customers", "customer_zip_code_prefix"),
    ("sellers", "seller_zip_code_prefix"),
    ("geolocation", "geolocation_zip_code_prefix"),
)


def validate_database(
    engine: Engine,
    load_summary: dict[str, Any],
) -> dict[str, Any]:
    """Verify row counts, PKs, FKs, types, ZIP leading zeros, and preserved anomalies."""
    checks: list[dict[str, Any]] = []
    csv_counts = load_summary["csv_row_counts"]

    with engine.connect() as conn:
        # 1. Row-count parity across CSV, staging, analytics
        for tname in PIPELINE_ORDER:
            expected = int(csv_counts[tname])
            stg_cnt = int(conn.execute(text(f"SELECT COUNT(*) FROM staging.{tname};")).scalar_one())
            ana_cnt = int(conn.execute(text(f"SELECT COUNT(*) FROM analytics.{tname};")).scalar_one())
            ok = (stg_cnt == expected) and (ana_cnt == expected)
            checks.append(
                {
                    "check": f"row_count.{tname}",
                    "status": "PASS" if ok else "FAIL",
                    "passed": ok,
                    "detail": f"csv={expected:,}, staging={stg_cnt:,}, analytics={ana_cnt:,}",
                }
            )

        # 2. Leading-zero ZIP prefix preservation in analytics.*
        zip_results: dict[str, dict[str, int]] = {}
        for tname, col in ZIP_CHECK_COLUMNS:
            lz = int(
                conn.execute(
                    text(f"SELECT COUNT(*) FROM analytics.{tname} WHERE {col} LIKE '0%';")
                ).scalar_one()
            )
            bad_len = int(
                conn.execute(
                    text(f"SELECT COUNT(*) FROM analytics.{tname} WHERE CHAR_LENGTH({col}) <> 5;")
                ).scalar_one()
            )
            ok = (lz > 0) and (bad_len == 0)
            zip_results[f"{tname}.{col}"] = {"leading_zero_rows": lz, "len_not_5": bad_len}
            checks.append(
                {
                    "check": f"zip_leading_zeros.{tname}.{col}",
                    "status": "PASS" if ok else "FAIL",
                    "passed": ok,
                    "detail": f"leading_zero_rows={lz:,}, len_not_5={bad_len}",
                }
            )

        # 3. Verify primary keys & foreign keys exist in pg_constraint
        constraints = conn.execute(
            text(
                """
                SELECT conname, contype
                FROM pg_constraint c
                JOIN pg_namespace n ON n.oid = c.connamespace
                WHERE n.nspname = 'analytics' AND c.contype IN ('p', 'f')
                ORDER BY contype, conname;
                """
            )
        ).fetchall()
        pks = [r[0] for r in constraints if r[1] == "p"]
        fks = [r[0] for r in constraints if r[1] == "f"]
        checks.append(
            {
                "check": "constraints.primary_keys_present",
                "status": "PASS" if len(pks) == 8 else "FAIL",
                "passed": len(pks) == 8,
                "detail": f"count={len(pks)}: {pks}",
            }
        )
        checks.append(
            {
                "check": "constraints.foreign_keys_present",
                "status": "PASS" if len(fks) == 6 else "FAIL",
                "passed": len(fks) == 6,
                "detail": f"count={len(fks)}: {fks}",
            }
        )

        # 4. Verify key column data types in information_schema
        dtype_rows = conn.execute(
            text(
                """
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'analytics'
                  AND (
                    (table_name = 'order_items' AND column_name IN ('price', 'freight_value'))
                    OR (table_name = 'order_payments' AND column_name = 'payment_value')
                    OR (table_name = 'orders' AND column_name = 'order_purchase_timestamp')
                    OR (table_name = 'customers' AND column_name = 'customer_zip_code_prefix')
                  )
                ORDER BY table_name, column_name;
                """
            )
        ).fetchall()
        dtype_map = {f"{r[0]}.{r[1]}": r[2] for r in dtype_rows}
        types_ok = (
            dtype_map.get("order_items.price") == "numeric"
            and dtype_map.get("order_items.freight_value") == "numeric"
            and dtype_map.get("order_payments.payment_value") == "numeric"
            and dtype_map.get("orders.order_purchase_timestamp") == "timestamp without time zone"
            and dtype_map.get("customers.customer_zip_code_prefix") == "character varying"
        )
        checks.append(
            {
                "check": "schema.verified_column_types",
                "status": "PASS" if types_ok else "FAIL",
                "passed": types_ok,
                "detail": str(dtype_map),
            }
        )

        # 5. Verify preserved Phase 3 anomalies remain intact in PostgreSQL
        anomalies = {
            "orders_chronology_inversions": int(
                conn.execute(
                    text("SELECT COUNT(*) FROM analytics.orders WHERE flag_has_chronology_issue;")
                ).scalar_one()
            ),
            "delivered_missing_timestamps": int(
                conn.execute(
                    text("SELECT COUNT(*) FROM analytics.orders WHERE flag_delivered_missing_timestamp;")
                ).scalar_one()
            ),
            "geolocation_outside_brazil_bounds": int(
                conn.execute(
                    text("SELECT COUNT(*) FROM analytics.geolocation WHERE flag_outside_brazil_bounds;")
                ).scalar_one()
            ),
            "products_missing_category": int(
                conn.execute(
                    text("SELECT COUNT(*) FROM analytics.products WHERE flag_category_missing;")
                ).scalar_one()
            ),
            "products_untranslated_category": int(
                conn.execute(
                    text("SELECT COUNT(*) FROM analytics.products WHERE flag_category_untranslated;")
                ).scalar_one()
            ),
        }

    failed = [c for c in checks if not c["passed"]]
    overall_status = "PASS" if not failed else "FAIL"

    return {
        "phase": "Phase 4 — PostgreSQL Database Design & Integration",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "overall_status": overall_status,
        "tables": {
            tname: {
                "clean_csv": TABLE_FILE_MAP[tname][1],
                "csv_rows": int(csv_counts[tname]),
                "staging_rows": int(load_summary["staging_row_counts"][tname]),
                "analytics_rows": int(load_summary["analytics_row_counts"][tname]),
            }
            for tname in PIPELINE_ORDER
        },
        "primary_keys": pks,
        "foreign_keys": fks,
        "zip_leading_zeros": zip_results,
        "preserved_anomalies": anomalies,
        "validation_checks": checks,
    }


def write_database_reports(
    report: dict[str, Any],
    *,
    json_path: Path = DATABASE_VALIDATION_JSON,
    md_path: Path = DATABASE_INTEGRATION_MD,
) -> tuple[Path, Path]:
    """Write machine-readable JSON and human-readable Markdown integration reports."""
    j_out = Path(json_path)
    j_out.parent.mkdir(parents=True, exist_ok=True)
    j_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        "# PostgreSQL Database Integration Report — RetailPulse AI",
        "",
        "**Phase:** Phase 4 — PostgreSQL Database Design & Integration  ",
        f"**Run Timestamp (UTC):** {report['generated_at_utc']}  ",
        f"**Overall Status:** **{report['overall_status']}**  ",
        "",
        "---",
        "",
        "## 1. Row Count Reconciliation (CSV vs `staging` vs `analytics`)",
        "",
        "| Table | Cleaned CSV | CSV Rows | `staging` Rows | `analytics` Rows |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for tname, tinfo in report["tables"].items():
        lines.append(
            f"| `{tname}` | `{tinfo['clean_csv']}` | {tinfo['csv_rows']:,} | "
            f"{tinfo['staging_rows']:,} | {tinfo['analytics_rows']:,} |"
        )

    lines.extend(
        [
            "",
            "## 2. Constraints & Preserved Source Anomalies",
            "",
            f"- **Primary Keys ({len(report['primary_keys'])}):** {', '.join(f'`{k}`' for k in report['primary_keys'])}",
            f"- **Foreign Keys ({len(report['foreign_keys'])}):** {', '.join(f'`{k}`' for k in report['foreign_keys'])}",
            "",
            "### Preserved Anomalies Verified in PostgreSQL",
            "",
        ]
    )
    for k, v in report["preserved_anomalies"].items():
        lines.append(f"- `{k}`: **{v:,}**")

    lines.extend(["", "## 3. Validation Checks", "", "| Check | Status | Detail |", "| --- | --- | --- |"])
    for c in report["validation_checks"]:
        lines.append(f"| `{c['check']}` | **{c['status']}** | {c['detail']} |")

    m_out = Path(md_path)
    m_out.parent.mkdir(parents=True, exist_ok=True)
    m_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return j_out, m_out
