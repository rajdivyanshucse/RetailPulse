"""Missing-value auditing and policy enforcement (no blanket fillna)."""

from __future__ import annotations

from typing import Any

import pandas as pd

ALLOWED_STRATEGIES = frozenset({"preserve_null", "preserve_null_and_flag"})


def audit_missing_values(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Compute null counts and percentages for every column in ``df``."""
    row_count = len(df)
    result: dict[str, dict[str, Any]] = {}
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        result[col] = {
            "null_count": null_count,
            "null_pct": round((null_count / row_count) * 100, 4) if row_count > 0 else 0.0,
        }
    return result


def apply_missing_value_policies(
    df: pd.DataFrame,
    table_name: str,
    policies: dict[str, dict[str, Any]],
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Verify and record declarative per-column missing-value policies.

    Intentionally forbids blanket ``fillna(0)`` or fabricating timestamps/categories.
    """
    out = df.copy()
    applied: list[dict[str, Any]] = []
    row_count = len(out)

    for col, policy in policies.items():
        if col not in out.columns:
            continue
        strategy = policy["strategy"]
        if strategy not in ALLOWED_STRATEGIES:
            raise ValueError(
                f"Disallowed or unknown missing-value strategy {strategy!r} for {table_name}.{col}"
            )
        null_count = int(out[col].isna().sum())
        applied.append(
            {
                "table": table_name,
                "column": col,
                "null_count": null_count,
                "null_pct": round((null_count / row_count) * 100, 4) if row_count > 0 else 0.0,
                "classification": policy["classification"],
                "expected": policy["expected"],
                "strategy": strategy,
                "rationale": policy["rationale"],
            }
        )
    return out, applied
