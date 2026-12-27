"""Post-cleaning data quality validation checks for RetailPulse AI."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.config.cleaning_config import (
    EXPECTED_ORDER_STATUSES,
    EXPECTED_PAYMENT_TYPES,
    EXPECTED_PRIMARY_KEYS,
    STRING_ID_COLUMNS,
    TABLES_REMOVE_EXACT_DUPLICATES,
    VALID_REVIEW_SCORES,
    ZIP_CODE_COLUMNS,
    ZIP_EXPECTED_LENGTH,
)
from src.validation.data_profiler import check_key_uniqueness


def _check(name: str, passed: bool, detail: str, *, severity: str = "error") -> dict[str, Any]:
    return {
        "check": name,
        "status": "PASS" if passed else ("WARN" if severity == "warning" else "FAIL"),
        "passed": bool(passed),
        "severity": severity,
        "detail": detail,
    }


def validate_cleaned_tables(
    raw_tables: dict[str, pd.DataFrame],
    clean_tables: dict[str, pd.DataFrame],
    duplicate_metrics: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Run row-count, duplicate, key, type, range, and categorical validations."""
    checks: list[dict[str, Any]] = []

    for tname, clean_df in clean_tables.items():
        raw_df = raw_tables[tname]
        raw_rows = len(raw_df)
        clean_rows = len(clean_df)
        removed = raw_rows - clean_rows

        # 1. Unexpected row loss check
        if tname in TABLES_REMOVE_EXACT_DUPLICATES:
            expected_removed = duplicate_metrics[tname]["duplicates_before"]
            checks.append(
                _check(
                    f"{tname}.row_loss_matches_exact_dups",
                    removed == expected_removed,
                    f"raw={raw_rows:,}, clean={clean_rows:,}, removed={removed:,}, expected_dups={expected_removed:,}",
                )
            )
            checks.append(
                _check(
                    f"{tname}.zero_exact_duplicates_after",
                    int(clean_df.duplicated(keep="first").sum()) == 0,
                    f"remaining_exact_duplicates={int(clean_df.duplicated(keep='first').sum())}",
                )
            )
        else:
            checks.append(
                _check(
                    f"{tname}.zero_unexpected_row_loss",
                    raw_rows == clean_rows,
                    f"raw={raw_rows:,}, clean={clean_rows:,}, removed={removed:,}",
                )
            )

        # 2. All original columns preserved
        missing_orig_cols = [c for c in raw_df.columns if c not in clean_df.columns]
        checks.append(
            _check(
                f"{tname}.original_columns_preserved",
                len(missing_orig_cols) == 0,
                f"missing_original_cols={missing_orig_cols}",
            )
        )

        # 3. Primary key uniqueness (where expected)
        pk_cols = EXPECTED_PRIMARY_KEYS.get(tname)
        if pk_cols is not None:
            pk_res = check_key_uniqueness(clean_df, pk_cols)
            checks.append(
                _check(
                    f"{tname}.primary_key_unique",
                    pk_res["is_unique"],
                    f"pk={list(pk_cols)}, null_keys={pk_res['null_key_rows']}, dup_keys={pk_res['duplicate_key_rows']}",
                )
            )

        # 4. String ID columns preserved non-numeric
        for col in STRING_ID_COLUMNS.get(tname, ()):
            if col in clean_df.columns:
                is_str = pd.api.types.is_string_dtype(clean_df[col])
                checks.append(
                    _check(
                        f"{tname}.{col}_is_string",
                        is_str,
                        f"dtype={clean_df[col].dtype}",
                    )
                )

        # 5. ZIP code length & digit checks
        for col in ZIP_CODE_COLUMNS.get(tname, ()):
            if col in clean_df.columns:
                s = clean_df[col].dropna().astype("string")
                bad_len = int((s.str.len() != ZIP_EXPECTED_LENGTH).sum())
                bad_digit = int((~s.str.match(r"^\d+$", na=False)).sum())
                checks.append(
                    _check(
                        f"{tname}.{col}_format_5_digits",
                        bad_len == 0 and bad_digit == 0,
                        f"bad_len={bad_len}, bad_digit={bad_digit}, leading_zeros={int(s.str.startswith('0').sum()):,}",
                    )
                )

    # 6. Domain-specific value checks (warning for preserved source anomalies, error for corruption)
    orders = clean_tables["orders"]
    unexpected_status = sorted(
        set(orders["order_status"].dropna().astype(str).unique()) - set(EXPECTED_ORDER_STATUSES)
    )
    checks.append(
        _check(
            "orders.expected_order_statuses",
            len(unexpected_status) == 0,
            f"unexpected={unexpected_status}",
        )
    )
    checks.append(
        _check(
            "orders.chronology_inversions_flagged",
            int(orders["flag_has_chronology_issue"].sum()) == 0,
            f"flagged_chronology_inversions={int(orders['flag_has_chronology_issue'].sum()):,} (preserved and flagged)",
            severity="warning",
        )
    )

    items = clean_tables["order_items"]
    checks.append(
        _check(
            "order_items.no_negative_price_or_freight",
            int((items["price"] <= 0).sum()) == 0 and int((items["freight_value"] < 0).sum()) == 0,
            f"price<=0: {int((items['price']<=0).sum())}, freight<0: {int((items['freight_value']<0).sum())}",
        )
    )

    payments = clean_tables["order_payments"]
    unexpected_pay = sorted(
        set(payments["payment_type"].dropna().astype(str).unique()) - set(EXPECTED_PAYMENT_TYPES)
    )
    checks.append(
        _check(
            "order_payments.expected_payment_types",
            len(unexpected_pay) == 0,
            f"unexpected={unexpected_pay}",
        )
    )
    checks.append(
        _check(
            "order_payments.no_negative_payment_value",
            int((payments["payment_value"] < 0).sum()) == 0,
            f"payment_value<0: {int((payments['payment_value']<0).sum())}, ==0: {int((payments['payment_value']==0).sum())} (preserved)",
        )
    )

    reviews = clean_tables["order_reviews"]
    invalid_scores = int((~reviews["review_score"].isin(VALID_REVIEW_SCORES)).sum())
    checks.append(
        _check(
            "order_reviews.valid_review_scores_1_to_5",
            invalid_scores == 0,
            f"invalid_scores={invalid_scores}",
        )
    )

    return checks


def validate_csv_roundtrip_leading_zeros(
    csv_paths: dict[str, Any],
) -> list[dict[str, Any]]:
    """Verify reloaded cleaned CSV files preserve leading-zero ZIP prefixes as strings."""
    checks: list[dict[str, Any]] = []
    for tname, cols in ZIP_CODE_COLUMNS.items():
        path = csv_paths.get(tname)
        if path is None:
            continue
        reloaded = pd.read_csv(path, dtype={c: str for c in cols}, usecols=list(cols))
        for col in cols:
            s = reloaded[col].dropna()
            bad_len = int((s.str.len() != ZIP_EXPECTED_LENGTH).sum())
            lz = int(s.str.startswith("0").sum())
            checks.append(
                _check(
                    f"csv_roundtrip.{tname}.{col}_leading_zeros",
                    bad_len == 0 and lz > 0,
                    f"leading_zero_rows={lz:,}, len_not_5={bad_len}",
                )
            )
    return checks
