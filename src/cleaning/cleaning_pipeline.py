"""Modular, auditable Phase 3 data cleaning and preprocessing pipeline."""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.cleaning.business_rules import (
    apply_category_translation_rules,
    apply_geolocation_rules,
    apply_order_items_rules,
    apply_order_payments_rules,
    apply_order_reviews_rules,
    apply_products_rules,
)
from src.cleaning.categorical_cleaning import (
    clean_city_and_state_columns,
    standardize_categorical_columns,
)
from src.cleaning.date_cleaning import (
    flag_order_chronology,
    flag_review_chronology,
    parse_datetime_columns,
)
from src.cleaning.datatype_standardization import (
    build_dtype_snapshot,
    standardize_numeric_columns,
)
from src.cleaning.duplicates import (
    audit_repeated_keys,
    count_exact_duplicates,
    remove_exact_duplicates,
)
from src.cleaning.identifier_cleaning import (
    clean_identifier_columns,
    clean_zip_code_columns,
)
from src.cleaning.missing_values import (
    apply_missing_value_policies,
    audit_missing_values,
)
from src.config.cleaning_config import (
    CATEGORICAL_COLUMNS,
    CITY_COLUMNS,
    DATE_COLUMNS,
    FLOAT_COLUMNS,
    MISSING_VALUE_POLICIES,
    NULLABLE_INT_COLUMNS,
    PIPELINE_ORDER,
    PROCESSED_DIR,
    RAW_DIR,
    STATE_COLUMNS,
    STRING_ID_COLUMNS,
    TABLE_FILE_MAP,
    TABLES_REMOVE_EXACT_DUPLICATES,
    ZIP_CODE_COLUMNS,
)
from src.ingestion.dataset_loader import compute_sha256, load_csv_as_text
from src.utils.logging_config import get_logger
from src.validation.data_quality_checks import (
    validate_cleaned_tables,
    validate_csv_roundtrip_leading_zeros,
)
from src.validation.relationship_checks import validate_relationships

logger = get_logger("cleaning.pipeline")


def _snapshot_raw_checksums(raw_dir: Path) -> dict[str, str]:
    checksums: dict[str, str] = {}
    for tname in PIPELINE_ORDER:
        raw_filename, _ = TABLE_FILE_MAP[tname]
        checksums[raw_filename] = compute_sha256(raw_dir / raw_filename)
    return checksums


def _load_raw_tables_as_text(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Load every raw CSV strictly as text so IDs and leading zeros are never altered on load."""
    raw_tables: dict[str, pd.DataFrame] = {}
    for tname in PIPELINE_ORDER:
        raw_filename, _ = TABLE_FILE_MAP[tname]
        df, _ = load_csv_as_text(raw_dir / raw_filename)
        # Convert literal CSV empty strings to NA on a copy for accurate null auditing.
        df = df.replace("", pd.NA)
        raw_tables[tname] = df
    return raw_tables


def _clean_single_table(
    tname: str,
    raw_df: pd.DataFrame,
    cleaned_so_far: dict[str, pd.DataFrame],
    raw_tables: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply modular cleaning steps to a copy of a single table and collect audit metadata."""
    df = raw_df.copy()
    rows_before = len(df)
    cols_before = df.shape[1]
    nulls_before = audit_missing_values(df)
    dtypes_before = build_dtype_snapshot(df)
    dups_before = count_exact_duplicates(df)

    transformations: list[str] = []
    issues_preserved: list[str] = []
    rule_metrics: dict[str, Any] = {}
    repeated_key_audits: dict[str, Any] = {}
    exclusion_reason = "No rows removed."

    # 1. Identifiers & ZIP codes
    id_cols = STRING_ID_COLUMNS.get(tname, ())
    if id_cols:
        df, _ = clean_identifier_columns(df, id_cols)
        transformations.append(f"Standardized IDs as trimmed strings: {list(id_cols)}")

    zip_cols = ZIP_CODE_COLUMNS.get(tname, ())
    if zip_cols:
        df, zip_info = clean_zip_code_columns(df, zip_cols)
        transformations.append(f"Preserved 5-char zero-padded ZIP strings: {list(zip_cols)}")
        rule_metrics["zip_cleaning"] = zip_info

    # 2. Text / City / State / Categorical normalization
    city_cols = CITY_COLUMNS.get(tname, ())
    state_cols = STATE_COLUMNS.get(tname, ())
    if city_cols or state_cols:
        df, city_info = clean_city_and_state_columns(
            df,
            city_cols=city_cols,
            state_cols=state_cols,
            add_ascii_city_col=(tname == "geolocation"),
        )
        transformations.append("Normalized city (trim/lower) and state (trim/upper)")
        if tname == "geolocation":
            transformations.append("Added geolocation_city_normalized (ASCII-folded, original preserved)")
        rule_metrics["text_normalization"] = city_info

    cat_cols = CATEGORICAL_COLUMNS.get(tname, ())
    if cat_cols:
        df, _ = standardize_categorical_columns(df, cat_cols)
        transformations.append(f"Cast categorical columns: {list(cat_cols)}")

    # 3. Datetime parsing
    date_cols = DATE_COLUMNS.get(tname, ())
    if date_cols:
        df, date_info = parse_datetime_columns(df, date_cols)
        transformations.append(f"Parsed timestamps (naive local, NaT preserved): {list(date_cols)}")
        rule_metrics["date_parsing"] = date_info

    # 4. Numeric & nullable-integer dtype standardization
    float_cols = FLOAT_COLUMNS.get(tname, ())
    int_cols = NULLABLE_INT_COLUMNS.get(tname, ())
    if float_cols or int_cols:
        df, _ = standardize_numeric_columns(
            df, float_cols=float_cols, nullable_int_cols=int_cols
        )
        transformations.append(
            f"Standardized numeric dtypes (float64={list(float_cols)}, Int64={list(int_cols)})"
        )

    # 5. Exact duplicate handling (only where justified)
    if tname in TABLES_REMOVE_EXACT_DUPLICATES:
        df, dup_metrics = remove_exact_duplicates(df, tname)
        transformations.append(f"Removed {dup_metrics['rows_removed']:,} exact duplicate rows")
        exclusion_reason = (
            f"Removed {dup_metrics['rows_removed']:,} exact duplicate rows across all 5 columns."
        )
    else:
        dup_metrics = {
            "action": "preserved_all_rows",
            "rows_before": int(rows_before),
            "rows_after": int(len(df)),
            "duplicates_before": int(dups_before),
            "duplicates_after": count_exact_duplicates(df),
            "rows_removed": 0,
            "removed_pct": 0.0,
        }

    # 6. Declarative missing-value policy enforcement
    policies = MISSING_VALUE_POLICIES.get(tname, {})
    df, missing_policy_log = apply_missing_value_policies(df, tname, policies)

    # 7. Table-specific non-destructive business rules & repeated-key audits
    if tname == "customers":
        repeated_key_audits["repeated_customer_unique_id"] = audit_repeated_keys(
            df, ["customer_unique_id"], "customer_unique_id"
        )
        issues_preserved.append("Repeated customer_unique_id rows preserved for retention analysis")

    elif tname == "geolocation":
        df, geo_metrics = apply_geolocation_rules(df)
        rule_metrics.update(geo_metrics)
        transformations.append("Added flag_outside_brazil_bounds (no rows deleted)")
        issues_preserved.append(
            f"{geo_metrics['rows_outside_brazil_bounds']} rows outside approx Brazil bounds preserved & flagged"
        )
        issues_preserved.append("Multiple coordinate rows per ZIP prefix preserved")

    elif tname == "orders":
        df, chrono_metrics = flag_order_chronology(df)
        rule_metrics.update(chrono_metrics)
        transformations.append("Added chronological sequence & delivered-missing-timestamp flags")
        issues_preserved.append(
            f"{chrono_metrics['orders_with_any_chronology_issue']:,} orders with timestamp inversions preserved & flagged"
        )
        issues_preserved.append(
            f"{chrono_metrics['delivered_missing_any_timestamp']} delivered orders missing milestone timestamp(s)"
        )
        issues_preserved.append("All order statuses preserved (including canceled/unavailable)")
        issues_preserved.append(
            f"Estimated delivery midnight timestamps preserved ({chrono_metrics['estimated_delivery_at_midnight_count']:,} rows)"
        )

    elif tname == "order_items":
        df, item_metrics = apply_order_items_rules(df)
        rule_metrics.update(item_metrics)
        repeated_key_audits["repeated_order_id"] = audit_repeated_keys(df, ["order_id"], "order_id")
        transformations.append("Added price/freight anomaly flags (freight kept separate from price)")
        issues_preserved.append(f"{item_metrics['freight_zero']} rows with freight_value == 0 preserved & flagged")
        issues_preserved.append("Multiple line items per order preserved")

    elif tname == "order_payments":
        df, pay_metrics = apply_order_payments_rules(df)
        rule_metrics.update(pay_metrics)
        repeated_key_audits["repeated_order_id"] = audit_repeated_keys(df, ["order_id"], "order_id")
        transformations.append("Added payment anomaly flags (split payments preserved)")
        issues_preserved.append(
            f"payment_value==0: {pay_metrics['payment_value_le_zero']}, "
            f"installments==0: {pay_metrics['payment_installments_zero']}, "
            f"not_defined: {pay_metrics['payment_type_not_defined']}"
        )
        issues_preserved.append("Multiple payment records per order preserved")

    elif tname == "order_reviews":
        df, rev_ts_metrics = flag_review_chronology(df)
        df, rev_metrics = apply_order_reviews_rules(df)
        rule_metrics.update(rev_ts_metrics)
        rule_metrics.update(rev_metrics)
        rev_id_audit = audit_repeated_keys(df, ["review_id"], "review_id")
        order_id_audit = audit_repeated_keys(df, ["order_id"], "order_id")
        repeated_key_audits["repeated_review_ids"] = rev_id_audit["repeated_rows_preserved"]
        repeated_key_audits["repeated_order_ids"] = order_id_audit["repeated_rows_preserved"]
        transformations.append("Added review comment presence, score validity, and chronology flags")
        issues_preserved.append(
            f"Duplicate review_id rows ({rev_id_audit['repeated_rows_preserved']}) and multi-review orders "
            f"({order_id_audit['repeated_rows_preserved']}) preserved under composite key (review_id, order_id)"
        )
        issues_preserved.append("Null review titles/messages preserved")

    elif tname == "products":
        df, prod_metrics = apply_products_rules(
            df, cleaned_so_far["product_category_translation"]
        )
        rule_metrics.update(prod_metrics)
        transformations.append("Added flag_category_missing, flag_category_untranslated, flag_weight_le_zero")
        issues_preserved.append(
            f"{prod_metrics['category_missing_count']} null categories and "
            f"{prod_metrics['category_untranslated_count']} untranslated products preserved"
        )
        issues_preserved.append(
            f"Source column spelling preserved: {prod_metrics['source_typo_columns_preserved']}"
        )
        issues_preserved.append(f"{prod_metrics['weight_le_zero_count']} zero-weight products preserved")

    elif tname == "product_category_translation":
        df, trans_metrics = apply_category_translation_rules(
            df, raw_tables.get("products")
        )
        rule_metrics.update(trans_metrics)
        transformations.append("Preserved original Portuguese and English category mappings")
        issues_preserved.append(
            f"Unmatched product categories not invented: {trans_metrics['unmatched_product_categories']}"
        )

    elif tname == "sellers":
        issues_preserved.append("All seller rows and 5-char ZIP strings preserved")

    raw_filename, clean_filename = TABLE_FILE_MAP[tname]
    audit_entry: dict[str, Any] = {
        "raw_filename": raw_filename,
        "clean_filename": clean_filename,
        "rows_before": int(rows_before),
        "rows_after": int(len(df)),
        "rows_removed": int(rows_before - len(df)),
        "cols_before": int(cols_before),
        "cols_after": int(df.shape[1]),
        "nulls_before": nulls_before,
        "nulls_after": audit_missing_values(df),
        "dtypes_before": dtypes_before,
        "dtypes_after": build_dtype_snapshot(df),
        "duplicates": dup_metrics,
        "missing_value_policies": missing_policy_log,
        "transformations": transformations,
        "issues_preserved": issues_preserved,
        "exclusion_reason": exclusion_reason,
        "rule_metrics": rule_metrics,
        "audit_repeated_keys": repeated_key_audits,
    }
    return df, audit_entry


def _write_clean_csv(df: pd.DataFrame, destination: Path) -> None:
    """Write a cleaned DataFrame to CSV preserving timestamps and string IDs/ZIPs."""
    df.to_csv(
        destination,
        index=False,
        encoding="utf-8",
        na_rep="",
        date_format="%Y-%m-%d %H:%M:%S",
    )


def execute_cleaning_pipeline(
    *,
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Execute full Phase 3 cleaning, validation, safe staged export, and immutability check."""
    raw_path = Path(raw_dir)
    proc_path = Path(processed_dir)
    proc_path.mkdir(parents=True, exist_ok=True)

    logger.info("Starting Phase 3 cleaning pipeline", extra={"context": {"raw_dir": str(raw_path)}})
    checksums_before = _snapshot_raw_checksums(raw_path)
    raw_tables = _load_raw_tables_as_text(raw_path)

    clean_tables: dict[str, pd.DataFrame] = {}
    table_audits: dict[str, dict[str, Any]] = {}
    duplicate_metrics: dict[str, dict[str, Any]] = {}

    for tname in PIPELINE_ORDER:
        cleaned_df, audit_entry = _clean_single_table(
            tname, raw_tables[tname], clean_tables, raw_tables
        )
        clean_tables[tname] = cleaned_df
        table_audits[tname] = audit_entry
        duplicate_metrics[tname] = audit_entry["duplicates"]
        logger.info(
            "Cleaned table",
            extra={
                "context": {
                    "table": tname,
                    "rows_before": audit_entry["rows_before"],
                    "rows_after": audit_entry["rows_after"],
                    "removed": audit_entry["rows_removed"],
                }
            },
        )

    # Run validation checks BEFORE replacing any prior processed outputs.
    quality_checks = validate_cleaned_tables(raw_tables, clean_tables, duplicate_metrics)
    rel_summary = validate_relationships(clean_tables)

    # Stage CSVs into a temporary directory under processed_dir so previous outputs survive failures.
    staging_dir = proc_path / "_staging"
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    staged_paths: dict[str, Path] = {}
    try:
        for tname in PIPELINE_ORDER:
            _, clean_filename = TABLE_FILE_MAP[tname]
            dest = staging_dir / clean_filename
            _write_clean_csv(clean_tables[tname], dest)
            staged_paths[tname] = dest

        roundtrip_checks = validate_csv_roundtrip_leading_zeros(staged_paths)
        all_checks = quality_checks + rel_summary["checks"] + roundtrip_checks
        failed_checks = [c for c in all_checks if c["status"] == "FAIL"]

        checksums_after = _snapshot_raw_checksums(raw_path)
        raw_immutability_ok = checksums_before == checksums_after
        if not raw_immutability_ok:
            raise RuntimeError("Raw dataset SHA-256 checksums changed during cleaning!")

        if failed_checks:
            raise RuntimeError(
                f"Cleaning validation failed ({len(failed_checks)} failures): "
                f"{[c['check'] for c in failed_checks]}"
            )

        # Validation passed: atomically replace target files inside data/processed/.
        for tname, staged_file in staged_paths.items():
            target = proc_path / staged_file.name
            staged_file.replace(target)
    finally:
        if staging_dir.exists():
            shutil.rmtree(staging_dir)

    audit_payload: dict[str, Any] = {
        "phase": "Phase 3 — Data Cleaning & Preprocessing",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "overall_status": "PASS",
        "raw_dir": str(raw_path),
        "processed_dir": str(proc_path),
        "raw_immutability_verified": raw_immutability_ok,
        "raw_sha256_checksums": checksums_after,
        "tables": table_audits,
        "validation_checks": all_checks,
        "foreign_key_results": rel_summary["fk_results"],
        "relationship_preservation": rel_summary["relationship_preservation"],
    }
    return clean_tables, audit_payload
