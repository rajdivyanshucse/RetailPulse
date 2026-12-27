"""Numeric and nullable-integer dtype standardization without rounding precision."""

from __future__ import annotations

from typing import Any, Sequence

import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger("cleaning.datatype_standardization")


def build_dtype_snapshot(df: pd.DataFrame) -> dict[str, str]:
    """Return a serializable mapping of column name to dtype string."""
    return {col: str(dtype) for col, dtype in df.dtypes.items()}


def standardize_numeric_columns(
    df: pd.DataFrame,
    *,
    float_cols: Sequence[str] = (),
    nullable_int_cols: Sequence[str] = (),
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Cast float measures and nullable integer columns while preserving precision."""
    out = df.copy()
    details: dict[str, Any] = {}

    for col in float_cols:
        if col not in out.columns:
            continue
        raw = out[col].astype("string").str.strip().mask(lambda s: s == "", pd.NA)
        non_null_before = int(raw.notna().sum())
        converted = pd.to_numeric(raw, errors="coerce").astype("float64")
        non_null_after = int(converted.notna().sum())
        coerced = non_null_before - non_null_after
        if coerced > 0:
            logger.warning(
                "Non-numeric float values coerced to NaN",
                extra={"context": {"column": col, "coerced_count": coerced}},
            )
        out[col] = converted
        details[col] = {
            "dtype": str(converted.dtype),
            "coerced_to_null": coerced,
            "null_count": int(converted.isna().sum()),
        }

    for col in nullable_int_cols:
        if col not in out.columns:
            continue
        raw = out[col].astype("string").str.strip().mask(lambda s: s == "", pd.NA)
        non_null_before = int(raw.notna().sum())
        num = pd.to_numeric(raw, errors="coerce")
        fractional = int((num.dropna() % 1 != 0).sum())
        if fractional > 0:
            raise ValueError(
                f"Cannot safely cast column {col!r} to Int64: {fractional} non-integer values found."
            )
        converted = num.astype("Int64")
        non_null_after = int(converted.notna().sum())
        coerced = non_null_before - non_null_after
        out[col] = converted
        details[col] = {
            "dtype": str(converted.dtype),
            "coerced_to_null": coerced,
            "null_count": int(converted.isna().sum()),
        }

    return out, details
