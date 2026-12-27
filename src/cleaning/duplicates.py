"""Duplicate removal (exact rows only where justified) and key-duplication auditing."""

from __future__ import annotations

from typing import Any, Sequence

import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger("cleaning.duplicates")


def count_exact_duplicates(df: pd.DataFrame) -> int:
    """Return the count of exact duplicate rows across all columns."""
    return int(df.duplicated(keep="first").sum())


def remove_exact_duplicates(
    df: pd.DataFrame, table_name: str
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Drop exact duplicate rows across all columns on a copy of ``df``."""
    rows_before = len(df)
    dup_before = count_exact_duplicates(df)
    cleaned = df.drop_duplicates(keep="first").reset_index(drop=True)
    rows_after = len(cleaned)
    rows_removed = rows_before - rows_after
    metrics = {
        "action": "removed_exact_duplicates",
        "rows_before": int(rows_before),
        "rows_after": int(rows_after),
        "duplicates_before": int(dup_before),
        "duplicates_after": count_exact_duplicates(cleaned),
        "rows_removed": int(rows_removed),
        "removed_pct": round((rows_removed / rows_before) * 100, 4) if rows_before > 0 else 0.0,
    }
    logger.info(
        "Removed exact duplicate rows",
        extra={"context": {"table": table_name, "removed": rows_removed, "remaining": rows_after}},
    )
    return cleaned, metrics


def audit_repeated_keys(
    df: pd.DataFrame, key_columns: Sequence[str], label: str
) -> dict[str, Any]:
    """Audit repeated values in a key/grouping column WITHOUT dropping rows."""
    cols = list(key_columns)
    total_rows = len(df)
    dup_rows = int(df.duplicated(subset=cols, keep="first").sum())
    unique_count = int(len(df[cols].dropna().drop_duplicates()))
    return {
        "label": label,
        "columns": cols,
        "total_rows": int(total_rows),
        "unique_keys": unique_count,
        "repeated_rows_preserved": dup_rows,
    }
