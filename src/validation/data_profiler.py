"""Reusable data profiling and relationship validation utilities for RetailPulse AI.

Detection and reporting only — functions never mutate input DataFrames or raw files.
"""

from __future__ import annotations

import re
from typing import Any, Optional, Sequence

import numpy as np
import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger("validation.data_profiler")

IDENTIFIER_NAME_TOKENS = (
    "id",
    "zip",
    "postal",
    "cep",
    "prefix",
    "code",
    "phone",
    "cpf",
    "cnpj",
)
DATE_NAME_TOKENS = ("date", "timestamp", "_at", "time")
LEADING_ZERO_CANDIDATE_TOKENS = ("zip", "postal", "cep", "prefix", "code", "id")
_DIGITS_ONLY_RE = re.compile(r"^\d+$")
_LEADING_ZERO_RE = re.compile(r"^0\d+$")


def is_identifier_column(column_name: str, series: pd.Series) -> bool:
    """Heuristically identify ID/postal/code columns that should not be treated as measures."""
    lower = column_name.lower()
    if any(
        lower == tok
        or lower.endswith(f"_{tok}")
        or lower.startswith(f"{tok}_")
        or f"_{tok}_" in lower
        for tok in IDENTIFIER_NAME_TOKENS
    ):
        return True
    if pd.api.types.is_string_dtype(series) or pd.api.types.is_object_dtype(series):
        return False
    return False


def is_date_candidate_column(column_name: str) -> bool:
    """Check whether a column name suggests a date or timestamp field."""
    lower = column_name.lower()
    return any(tok in lower for tok in DATE_NAME_TOKENS)


def calculate_missing_values(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Calculate null counts and percentages for every column in ``df``."""
    row_count = len(df)
    summary: dict[str, dict[str, Any]] = {}
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_pct = round((null_count / row_count) * 100, 4) if row_count > 0 else 0.0
        summary[col] = {
            "null_count": null_count,
            "null_pct": null_pct,
            "non_null_count": row_count - null_count,
        }
    return summary


def detect_duplicates(df: pd.DataFrame, subset: Optional[Sequence[str]] = None) -> dict[str, Any]:
    """Count exact duplicate rows (all columns or specified subset)."""
    row_count = len(df)
    dup_count = int(df.duplicated(subset=list(subset) if subset else None, keep="first").sum())
    dup_pct = round((dup_count / row_count) * 100, 4) if row_count > 0 else 0.0
    return {
        "duplicate_rows": dup_count,
        "duplicate_pct": dup_pct,
        "subset": list(subset) if subset else None,
    }


def detect_leading_zeros(
    raw_series: pd.Series, column_name: str, *, sample_limit: int = 5
) -> Optional[dict[str, Any]]:
    """Inspect a raw string series for numeric values containing leading zeros."""
    non_empty = raw_series[raw_series.str.len() > 0]
    if len(non_empty) == 0:
        return None

    lower = column_name.lower()
    name_matches = any(tok in lower for tok in LEADING_ZERO_CANDIDATE_TOKENS)

    digits_mask = non_empty.str.match(_DIGITS_ONLY_RE, na=False)
    digits_count = int(digits_mask.sum())
    if digits_count == 0 and not name_matches:
        return None

    leading_zero_mask = non_empty.str.match(_LEADING_ZERO_RE, na=False)
    lz_count = int(leading_zero_mask.sum())
    if lz_count == 0 and not name_matches:
        return None

    lengths = non_empty[digits_mask].str.len()
    length_dist = (
        {str(int(k)): int(v) for k, v in lengths.value_counts().sort_index().items()}
        if len(lengths) > 0
        else {}
    )
    examples = non_empty[leading_zero_mask].drop_duplicates().head(sample_limit).tolist()
    return {
        "column": column_name,
        "non_empty_count": int(len(non_empty)),
        "digits_only_count": digits_count,
        "leading_zero_count": lz_count,
        "leading_zero_pct": round((lz_count / len(non_empty)) * 100, 4),
        "digit_length_distribution": length_dist,
        "sample_leading_zero_values": examples,
    }


def check_key_uniqueness(df: pd.DataFrame, columns: Sequence[str]) -> dict[str, Any]:
    """Evaluate whether ``columns`` form a unique non-null candidate key."""
    cols = list(columns)
    missing_cols = [c for c in cols if c not in df.columns]
    if missing_cols:
        raise KeyError(f"Columns not found for key check: {missing_cols}")

    row_count = len(df)
    null_key_rows = int(df[cols].isna().any(axis=1).sum())
    non_null_df = df[cols].dropna()
    non_null_rows = len(non_null_df)
    unique_count = int(len(non_null_df.drop_duplicates()))
    duplicate_key_rows = non_null_rows - unique_count
    is_unique = (row_count > 0) and (null_key_rows == 0) and (duplicate_key_rows == 0)

    return {
        "columns": cols,
        "total_rows": row_count,
        "null_key_rows": null_key_rows,
        "non_null_rows": non_null_rows,
        "unique_key_count": unique_count,
        "duplicate_key_rows": duplicate_key_rows,
        "is_unique": is_unique,
    }


def identify_candidate_primary_keys(
    df: pd.DataFrame, *, max_composite_check: Optional[Sequence[tuple[str, ...]]] = None
) -> dict[str, Any]:
    """Identify single-column candidate primary keys and optionally test composite keys."""
    single_pks: list[str] = []
    near_unique: list[dict[str, Any]] = []
    row_count = len(df)

    for col in df.columns:
        stats = check_key_uniqueness(df, [col])
        if stats["is_unique"]:
            single_pks.append(col)
        elif row_count > 0 and stats["unique_key_count"] / row_count >= 0.9:
            near_unique.append(stats)

    composite_results: list[dict[str, Any]] = []
    if max_composite_check:
        for combo in max_composite_check:
            if all(c in df.columns for c in combo):
                composite_results.append(check_key_uniqueness(df, combo))

    return {
        "single_column_candidates": single_pks,
        "near_unique_single_columns": near_unique,
        "composite_key_checks": composite_results,
    }


def compute_numerical_summary(series: pd.Series) -> dict[str, Any]:
    """Compute descriptive statistics and IQR outlier counts for a numeric series."""
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if len(clean) == 0:
        return {"count": 0}

    q1 = float(clean.quantile(0.25))
    median = float(clean.quantile(0.50))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr
    outliers_low = int((clean < lower_fence).sum())
    outliers_high = int((clean > upper_fence).sum())

    return {
        "count": int(len(clean)),
        "mean": round(float(clean.mean()), 4),
        "std": round(float(clean.std()), 4) if len(clean) > 1 else 0.0,
        "min": round(float(clean.min()), 4),
        "p05": round(float(clean.quantile(0.05)), 4),
        "q1": round(q1, 4),
        "median": round(median, 4),
        "q3": round(q3, 4),
        "p95": round(float(clean.quantile(0.95)), 4),
        "p99": round(float(clean.quantile(0.99)), 4),
        "max": round(float(clean.max()), 4),
        "zero_count": int((clean == 0).sum()),
        "negative_count": int((clean < 0).sum()),
        "iqr_lower_fence": round(lower_fence, 4),
        "iqr_upper_fence": round(upper_fence, 4),
        "iqr_outliers_low": outliers_low,
        "iqr_outliers_high": outliers_high,
        "iqr_outliers_total": outliers_low + outliers_high,
    }


def compute_date_summary(series: pd.Series) -> dict[str, Any]:
    """Identify min/max dates and unparseable values without mutating ``series``."""
    non_null = series.dropna()
    if len(non_null) == 0:
        return {
            "non_null_count": 0,
            "parsed_count": 0,
            "invalid_parse_count": 0,
            "min_date": None,
            "max_date": None,
        }
    parsed = pd.to_datetime(non_null, errors="coerce", format="mixed")
    valid = parsed.dropna()
    return {
        "non_null_count": int(len(non_null)),
        "parsed_count": int(len(valid)),
        "invalid_parse_count": int(len(non_null) - len(valid)),
        "min_date": valid.min().isoformat(sep=" ") if len(valid) > 0 else None,
        "max_date": valid.max().isoformat(sep=" ") if len(valid) > 0 else None,
    }


def compute_categorical_summary(
    series: pd.Series, *, top_n: int = 10
) -> dict[str, Any]:
    """Summarize cardinality and top value frequencies for a categorical/text column."""
    non_null = series.dropna()
    total_non_null = len(non_null)
    vc = non_null.value_counts()
    top_items = [
        {
            "value": str(val),
            "count": int(cnt),
            "pct_of_non_null": round((cnt / total_non_null) * 100, 4)
            if total_non_null > 0
            else 0.0,
        }
        for val, cnt in vc.head(top_n).items()
    ]
    return {
        "unique_non_null": int(vc.shape[0]),
        "top_values": top_items,
    }


def check_foreign_key_integrity(
    child_df: pd.DataFrame,
    child_col: str,
    parent_df: pd.DataFrame,
    parent_col: str,
    *,
    child_name: str = "child",
    parent_name: str = "parent",
) -> dict[str, Any]:
    """Analyze referential integrity and cardinality between child and parent keys."""
    if child_col not in child_df.columns:
        raise KeyError(f"Column {child_col!r} not in {child_name}")
    if parent_col not in parent_df.columns:
        raise KeyError(f"Column {parent_col!r} not in {parent_name}")

    child_non_null = child_df[child_col].dropna()
    parent_non_null = parent_df[parent_col].dropna()

    child_unique = set(child_non_null.unique())
    parent_unique = set(parent_non_null.unique())

    orphan_keys = child_unique - parent_unique
    matched_keys = child_unique & parent_unique
    orphan_child_rows = (
        int(child_non_null.isin(orphan_keys).sum()) if orphan_keys else 0
    )
    matched_child_rows = len(child_non_null) - orphan_child_rows
    match_rate_pct = (
        round((matched_child_rows / len(child_non_null)) * 100, 4)
        if len(child_non_null) > 0
        else 100.0
    )

    child_is_unique = len(child_non_null) == len(child_unique)
    parent_is_unique = len(parent_non_null) == len(parent_unique)
    if child_is_unique and parent_is_unique:
        cardinality = "1:1"
    elif (not child_is_unique) and parent_is_unique:
        cardinality = "N:1 (parent 1:N child)"
    elif child_is_unique and (not parent_is_unique):
        cardinality = "1:N (child unique, parent duplicates)"
    else:
        cardinality = "M:N (duplicates on both sides)"

    child_per_key = child_non_null.value_counts()
    parent_unmatched_keys = len(parent_unique - child_unique)

    return {
        "relationship": f"{child_name}.{child_col} -> {parent_name}.{parent_col}",
        "child_total_rows": int(len(child_df)),
        "child_null_keys": int(child_df[child_col].isna().sum()),
        "child_distinct_keys": int(len(child_unique)),
        "parent_total_rows": int(len(parent_df)),
        "parent_null_keys": int(parent_df[parent_col].isna().sum()),
        "parent_distinct_keys": int(len(parent_unique)),
        "matched_distinct_keys": int(len(matched_keys)),
        "orphan_distinct_keys": int(len(orphan_keys)),
        "orphan_child_rows": orphan_child_rows,
        "parent_keys_without_child": int(parent_unmatched_keys),
        "match_rate_pct": match_rate_pct,
        "child_is_unique": child_is_unique,
        "parent_is_unique": parent_is_unique,
        "cardinality": cardinality,
        "max_child_rows_per_key": int(child_per_key.max()) if len(child_per_key) > 0 else 0,
        "avg_child_rows_per_matched_key": round(float(child_per_key.mean()), 4)
        if len(child_per_key) > 0
        else 0.0,
        "sample_orphan_keys": sorted(str(k) for k in list(orphan_keys)[:5]),
    }


def profile_dataframe(
    df: pd.DataFrame,
    table_name: str,
    *,
    raw_text_df: Optional[pd.DataFrame] = None,
    composite_key_candidates: Optional[Sequence[tuple[str, ...]]] = None,
    top_n_categories: int = 10,
) -> dict[str, Any]:
    """Generate a comprehensive read-only profile dictionary for a DataFrame."""
    row_count, col_count = df.shape
    missing = calculate_missing_values(df)
    duplicates = detect_duplicates(df)
    pk_info = identify_candidate_primary_keys(
        df, max_composite_check=composite_key_candidates
    )

    columns_profile: dict[str, dict[str, Any]] = {}
    numerical_stats: dict[str, dict[str, Any]] = {}
    date_stats: dict[str, dict[str, Any]] = {}
    categorical_stats: dict[str, dict[str, Any]] = {}
    leading_zero_findings: list[dict[str, Any]] = []
    candidate_fks: list[str] = []

    for col in df.columns:
        series = df[col]
        unique_non_null = int(series.nunique(dropna=True))
        is_id = is_identifier_column(col, series)
        is_date = is_date_candidate_column(col)
        is_numeric = pd.api.types.is_numeric_dtype(series)

        if is_id and col not in pk_info["single_column_candidates"]:
            candidate_fks.append(col)

        col_entry: dict[str, Any] = {
            "dtype": str(series.dtype),
            "null_count": missing[col]["null_count"],
            "null_pct": missing[col]["null_pct"],
            "unique_non_null": unique_non_null,
            "is_identifier_like": is_id,
            "is_date_candidate": is_date,
        }

        if raw_text_df is not None and col in raw_text_df.columns:
            empty_str_count = int((raw_text_df[col] == "").sum())
            whitespace_only = int(
                ((raw_text_df[col].str.len() > 0) & (raw_text_df[col].str.strip() == "")).sum()
            )
            col_entry["raw_empty_string_count"] = empty_str_count
            col_entry["raw_whitespace_only_count"] = whitespace_only
            lz = detect_leading_zeros(raw_text_df[col], col)
            if lz is not None:
                leading_zero_findings.append(lz)

        if is_numeric and not is_id and not pd.api.types.is_bool_dtype(series):
            numerical_stats[col] = compute_numerical_summary(series)
        elif is_date:
            date_stats[col] = compute_date_summary(series)
        elif (
            pd.api.types.is_string_dtype(series)
            or pd.api.types.is_object_dtype(series)
            or isinstance(series.dtype, pd.CategoricalDtype)
        ):
            if not is_id or unique_non_null <= 50:
                categorical_stats[col] = compute_categorical_summary(
                    series, top_n=top_n_categories
                )

        columns_profile[col] = col_entry

    profile: dict[str, Any] = {
        "table_name": table_name,
        "row_count": int(row_count),
        "column_count": int(col_count),
        "columns": list(df.columns),
        "memory_usage_mb": round(float(df.memory_usage(deep=False).sum()) / (1024 * 1024), 4),
        "duplicates": duplicates,
        "candidate_primary_keys": pk_info,
        "candidate_foreign_key_columns": candidate_fks,
        "column_profiles": columns_profile,
        "numerical_stats": numerical_stats,
        "date_stats": date_stats,
        "categorical_stats": categorical_stats,
        "leading_zero_findings": leading_zero_findings,
    }
    logger.info(
        "Profiled table",
        extra={
            "context": {
                "table": table_name,
                "rows": row_count,
                "cols": col_count,
                "duplicates": duplicates["duplicate_rows"],
            }
        },
    )
    return profile
