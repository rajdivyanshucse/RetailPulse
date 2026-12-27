"""Categorical and text normalization utilities (null-safe, non-destructive)."""

from __future__ import annotations

import unicodedata
from typing import Any, Sequence

import pandas as pd


def normalize_text_series(
    series: pd.Series,
    *,
    lowercase: bool = False,
    uppercase: bool = False,
    collapse_whitespace: bool = True,
) -> tuple[pd.Series, int]:
    """Trim and normalize string casing/whitespace while preserving nulls.

    Returns ``(normalized_series, changed_row_count)``.
    """
    original = series.astype("string")
    cleaned = original.str.strip()
    if collapse_whitespace:
        cleaned = cleaned.str.replace(r"\s+", " ", regex=True)
    cleaned = cleaned.mask(cleaned == "", pd.NA)
    if lowercase:
        cleaned = cleaned.str.lower()
    elif uppercase:
        cleaned = cleaned.str.upper()

    # Count only values that changed (excluding NA->NA).
    both_valid = original.notna() & cleaned.notna()
    changed = int((original[both_valid] != cleaned[both_valid]).sum())
    return cleaned, changed


def to_ascii_normalized(series: pd.Series) -> pd.Series:
    """Fold Unicode diacritics to ASCII lowercase for matching/aggregation helpers."""
    def _fold(val: object) -> object:
        if pd.isna(val):
            return pd.NA
        text = str(val).strip().lower()
        text = " ".join(text.split())
        decomposed = unicodedata.normalize("NFKD", text)
        return decomposed.encode("ascii", errors="ignore").decode("ascii")

    return series.map(_fold).astype("string")


def clean_city_and_state_columns(
    df: pd.DataFrame,
    *,
    city_cols: Sequence[str] = (),
    state_cols: Sequence[str] = (),
    add_ascii_city_col: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Normalize city whitespace/lowercase and state uppercase without losing diacritics."""
    out = df.copy()
    details: dict[str, Any] = {}

    for col in city_cols:
        if col not in out.columns:
            continue
        cleaned, changed = normalize_text_series(out[col], lowercase=True)
        out[col] = cleaned
        details[col] = {
            "changed_values": changed,
            "unique_after": int(cleaned.nunique(dropna=True)),
        }
        if add_ascii_city_col:
            norm_col = f"{col}_normalized"
            out[norm_col] = to_ascii_normalized(cleaned)
            details[norm_col] = {
                "derived_from": col,
                "unique_ascii_folded": int(out[norm_col].nunique(dropna=True)),
            }

    for col in state_cols:
        if col not in out.columns:
            continue
        cleaned, changed = normalize_text_series(out[col], uppercase=True)
        out[col] = cleaned
        details[col] = {
            "changed_values": changed,
            "unique_after": int(cleaned.nunique(dropna=True)),
        }

    return out, details


def standardize_categorical_columns(
    df: pd.DataFrame, columns: Sequence[str]
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Trim whitespace and cast designated columns to pandas Categorical dtype."""
    out = df.copy()
    details: dict[str, Any] = {}
    for col in columns:
        if col not in out.columns:
            continue
        # Preserve original text/case for categories unless already uppercase state codes.
        cleaned, changed = normalize_text_series(out[col], lowercase=False)
        out[col] = cleaned.astype("category")
        details[col] = {
            "dtype": str(out[col].dtype),
            "changed_values": changed,
            "categories_count": int(out[col].nunique(dropna=True)),
        }
    return out, details
