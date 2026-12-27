"""Identifier and Brazilian postal-code (CEP) cleaning utilities."""

from __future__ import annotations

import re
from typing import Any, Sequence

import pandas as pd

from src.config.cleaning_config import ZIP_EXPECTED_LENGTH
from src.utils.logging_config import get_logger

logger = get_logger("cleaning.identifier_cleaning")
_DIGITS_ONLY_RE = re.compile(r"^\d+$")


def clean_identifier_columns(
    df: pd.DataFrame, columns: Sequence[str]
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Standardize identifier columns as trimmed strings without inventing null text."""
    out = df.copy()
    details: dict[str, Any] = {}
    for col in columns:
        if col not in out.columns:
            continue
        series = out[col].astype("string").str.strip()
        # Convert literal empty strings back to missing NA safely.
        series = series.mask(series == "", pd.NA)
        out[col] = series
        details[col] = {
            "dtype": str(out[col].dtype),
            "null_count": int(out[col].isna().sum()),
            "unique_count": int(out[col].nunique(dropna=True)),
        }
    return out, details


def clean_zip_code_columns(
    df: pd.DataFrame,
    columns: Sequence[str],
    *,
    expected_length: int = ZIP_EXPECTED_LENGTH,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Preserve postal codes as zero-padded strings without losing leading zeros.

    Only digit-only values shorter than ``expected_length`` are zero-padded;
    non-digit values are preserved unchanged and reported for review.
    """
    out = df.copy()
    details: dict[str, Any] = {}
    for col in columns:
        if col not in out.columns:
            continue
        raw = out[col].astype("string").str.strip()
        raw = raw.mask(raw == "", pd.NA)

        non_null = raw.dropna()
        is_digits = non_null.str.match(_DIGITS_ONLY_RE, na=False)
        non_digit_count = int((~is_digits).sum())
        short_digit_mask = is_digits & (non_null.str.len() < expected_length)
        padded_count = int(short_digit_mask.sum())

        if padded_count > 0:
            idx_to_pad = short_digit_mask[short_digit_mask].index
            raw.loc[idx_to_pad] = raw.loc[idx_to_pad].str.zfill(expected_length)

        non_null_after = raw.dropna()
        leading_zero_count = int(non_null_after.str.startswith("0", na=False).sum())
        length_mismatch_count = int((non_null_after.str.len() != expected_length).sum())

        if non_digit_count > 0 or length_mismatch_count > 0:
            logger.warning(
                "Postal code anomalies preserved for review",
                extra={
                    "context": {
                        "column": col,
                        "non_digit_count": non_digit_count,
                        "length_mismatch_count": length_mismatch_count,
                    }
                },
            )

        out[col] = raw
        details[col] = {
            "dtype": str(out[col].dtype),
            "padded_count": padded_count,
            "leading_zero_count": leading_zero_count,
            "non_digit_count": non_digit_count,
            "length_mismatch_count": length_mismatch_count,
        }
    return out, details
