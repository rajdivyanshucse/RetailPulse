"""Datetime parsing and chronological sequence flagging (never fabricates dates)."""

from __future__ import annotations

from typing import Any, Sequence

import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger("cleaning.date_cleaning")


def parse_datetime_columns(
    df: pd.DataFrame, columns: Sequence[str]
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Parse timestamp columns into naive ``datetime64`` while preserving nulls."""
    out = df.copy()
    details: dict[str, Any] = {}
    for col in columns:
        if col not in out.columns:
            continue
        raw = out[col].astype("string").str.strip()
        raw = raw.mask(raw == "", pd.NA)
        non_null_before = int(raw.notna().sum())
        parsed = pd.to_datetime(raw, errors="coerce", format="mixed")
        non_null_after = int(parsed.notna().sum())
        unparseable = non_null_before - non_null_after

        if unparseable > 0:
            logger.warning(
                "Unparseable timestamps coerced to NaT",
                extra={"context": {"column": col, "unparseable_count": unparseable}},
            )

        out[col] = parsed
        details[col] = {
            "dtype": str(parsed.dtype),
            "null_before": int(raw.isna().sum()),
            "null_after": int(parsed.isna().sum()),
            "unparseable_coerced_to_nat": unparseable,
            "min_timestamp": parsed.min().isoformat(sep=" ") if non_null_after > 0 else None,
            "max_timestamp": parsed.max().isoformat(sep=" ") if non_null_after > 0 else None,
        }
    return out, details


def flag_order_chronology(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Add non-destructive boolean flags for invalid order timestamp sequences."""
    out = df.copy()

    def _lt(left: str, right: str) -> pd.Series:
        return (out[left].notna() & out[right].notna() & (out[left] < out[right])).astype(bool)

    out["flag_approved_before_purchase"] = _lt("order_approved_at", "order_purchase_timestamp")
    out["flag_carrier_before_approved"] = _lt("order_delivered_carrier_date", "order_approved_at")
    out["flag_carrier_before_purchase"] = _lt("order_delivered_carrier_date", "order_purchase_timestamp")
    out["flag_delivered_before_carrier"] = _lt("order_delivered_customer_date", "order_delivered_carrier_date")
    out["flag_delivered_before_purchase"] = _lt("order_delivered_customer_date", "order_purchase_timestamp")

    out["flag_has_chronology_issue"] = (
        out["flag_approved_before_purchase"]
        | out["flag_carrier_before_approved"]
        | out["flag_carrier_before_purchase"]
        | out["flag_delivered_before_carrier"]
        | out["flag_delivered_before_purchase"]
    )
    out["flag_delivered_missing_timestamp"] = (
        (out["order_status"].astype("string") == "delivered")
        & (
            out["order_approved_at"].isna()
            | out["order_delivered_carrier_date"].isna()
            | out["order_delivered_customer_date"].isna()
        )
    )

    est_midnight = int(
        (out["order_estimated_delivery_date"].dt.strftime("%H:%M:%S") == "00:00:00").sum()
    )
    metrics = {
        "approved_before_purchase": int(out["flag_approved_before_purchase"].sum()),
        "carrier_before_approved": int(out["flag_carrier_before_approved"].sum()),
        "carrier_before_purchase": int(out["flag_carrier_before_purchase"].sum()),
        "delivered_before_carrier": int(out["flag_delivered_before_carrier"].sum()),
        "delivered_before_purchase": int(out["flag_delivered_before_purchase"].sum()),
        "orders_with_any_chronology_issue": int(out["flag_has_chronology_issue"].sum()),
        "delivered_missing_any_timestamp": int(out["flag_delivered_missing_timestamp"].sum()),
        "estimated_delivery_at_midnight_count": est_midnight,
    }
    return out, metrics


def flag_review_chronology(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Flag reviews where ``review_answer_timestamp`` precedes ``review_creation_date``."""
    out = df.copy()
    flag = (
        out["review_answer_timestamp"].notna()
        & out["review_creation_date"].notna()
        & (out["review_answer_timestamp"] < out["review_creation_date"])
    ).astype(bool)
    out["flag_answer_before_creation"] = flag
    return out, {"answer_before_creation": int(flag.sum())}
