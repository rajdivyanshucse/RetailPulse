"""Domain-specific non-destructive business rules and flag annotations."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.config.cleaning_config import (
    BRAZIL_LAT_MAX,
    BRAZIL_LAT_MIN,
    BRAZIL_LNG_MAX,
    BRAZIL_LNG_MIN,
    HIGH_INSTALLMENT_THRESHOLD,
    VALID_REVIEW_SCORES,
)


def apply_geolocation_rules(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Flag coordinates outside approximate Brazil bounding box without dropping rows."""
    out = df.copy()
    lat_out = (out["geolocation_lat"] < BRAZIL_LAT_MIN) | (out["geolocation_lat"] > BRAZIL_LAT_MAX)
    lng_out = (out["geolocation_lng"] < BRAZIL_LNG_MIN) | (out["geolocation_lng"] > BRAZIL_LNG_MAX)
    out["flag_outside_brazil_bounds"] = (lat_out | lng_out).fillna(False).astype(bool)

    zip_counts = out.groupby("geolocation_zip_code_prefix").size()
    metrics = {
        "distinct_zip_prefixes": int(zip_counts.shape[0]),
        "avg_rows_per_zip": round(float(zip_counts.mean()), 2) if len(zip_counts) > 0 else 0.0,
        "max_rows_per_zip": int(zip_counts.max()) if len(zip_counts) > 0 else 0,
        "lat_outside_brazil_bounds": int(lat_out.sum()),
        "lng_outside_brazil_bounds": int(lng_out.sum()),
        "rows_outside_brazil_bounds": int(out["flag_outside_brazil_bounds"].sum()),
        "aggregation_strategy_documented": (
            "For future ZIP-level joins (Phase 4+), filter to flag_outside_brazil_bounds == False, "
            "aggregate lat/lng using median per geolocation_zip_code_prefix (robust to residual outliers), "
            "and pick modal city/state on geolocation_city_normalized."
        ),
    }
    return out, metrics


def build_geolocation_zip_summary(geo_clean_df: pd.DataFrame) -> pd.DataFrame:
    """Reusable helper returning 1 row per ZIP prefix using median in-bounds coordinates.

    Not written over ``geolocation_clean.csv`` — provided for downstream star-schema phases.
    """
    in_bounds = geo_clean_df.loc[~geo_clean_df["flag_outside_brazil_bounds"]].copy()
    city_col = (
        "geolocation_city_normalized"
        if "geolocation_city_normalized" in in_bounds.columns
        else "geolocation_city"
    )
    coords = in_bounds.groupby("geolocation_zip_code_prefix", as_index=False).agg(
        median_lat=("geolocation_lat", "median"),
        median_lng=("geolocation_lng", "median"),
        point_count=("geolocation_lat", "size"),
        state=("geolocation_state", lambda s: s.mode().iloc[0] if not s.mode().empty else pd.NA),
        city_normalized=(city_col, lambda s: s.mode().iloc[0] if not s.mode().empty else pd.NA),
    )
    return coords


def apply_order_items_rules(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Validate price and freight_value non-destructively (never merges freight into price)."""
    out = df.copy()
    out["flag_price_le_zero"] = (out["price"] <= 0).fillna(False).astype(bool)
    out["flag_freight_negative"] = (out["freight_value"] < 0).fillna(False).astype(bool)
    out["flag_freight_zero"] = (out["freight_value"] == 0).fillna(False).astype(bool)
    return out, {
        "price_le_zero": int(out["flag_price_le_zero"].sum()),
        "freight_negative": int(out["flag_freight_negative"].sum()),
        "freight_zero": int(out["flag_freight_zero"].sum()),
        "total_price_brl": round(float(out["price"].sum()), 2),
        "total_freight_brl": round(float(out["freight_value"].sum()), 2),
    }


def apply_order_payments_rules(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Flag payment anomalies while preserving all split/multiple payment records."""
    out = df.copy()
    out["flag_payment_value_le_zero"] = (out["payment_value"] <= 0).fillna(False).astype(bool)
    out["flag_installments_zero"] = (out["payment_installments"] == 0).fillna(False).astype(bool)
    out["flag_payment_type_not_defined"] = (
        out["payment_type"].astype("string") == "not_defined"
    ).fillna(False).astype(bool)
    out["flag_high_installments"] = (
        out["payment_installments"] > HIGH_INSTALLMENT_THRESHOLD
    ).fillna(False).astype(bool)
    return out, {
        "payment_value_le_zero": int(out["flag_payment_value_le_zero"].sum()),
        "payment_installments_zero": int(out["flag_installments_zero"].sum()),
        "payment_type_not_defined": int(out["flag_payment_type_not_defined"].sum()),
        "high_installments_gt_12": int(out["flag_high_installments"].sum()),
        "total_payment_value_brl": round(float(out["payment_value"].sum()), 2),
    }


def apply_order_reviews_rules(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Flag score validity and comment presence without dropping null comments."""
    out = df.copy()
    out["flag_invalid_review_score"] = (
        ~out["review_score"].isin(VALID_REVIEW_SCORES)
    ).fillna(True).astype(bool)
    out["flag_has_comment_title"] = out["review_comment_title"].notna() & (
        out["review_comment_title"].astype("string").str.strip() != ""
    )
    out["flag_has_comment_message"] = out["review_comment_message"].notna() & (
        out["review_comment_message"].astype("string").str.strip() != ""
    )
    return out, {
        "invalid_review_score_count": int(out["flag_invalid_review_score"].sum()),
        "missing_review_score_count": int(out["review_score"].isna().sum()),
        "missing_comment_title_count": int(out["review_comment_title"].isna().sum()),
        "missing_comment_message_count": int(out["review_comment_message"].isna().sum()),
        "has_comment_title_count": int(out["flag_has_comment_title"].sum()),
        "has_comment_message_count": int(out["flag_has_comment_message"].sum()),
    }


def apply_products_rules(
    df: pd.DataFrame, translation_df: pd.DataFrame
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Flag missing/untranslated categories and zero/negative weights without altering source labels."""
    out = df.copy()
    known_pt = set(translation_df["product_category_name"].astype("string").dropna().unique())
    pt_series = out["product_category_name"].astype("string")

    out["flag_category_missing"] = pt_series.isna()
    out["flag_category_untranslated"] = pt_series.notna() & (~pt_series.isin(known_pt))
    out["flag_weight_le_zero"] = (out["product_weight_g"] <= 0).fillna(False).astype(bool)

    untranslated_names = sorted(pt_series[out["flag_category_untranslated"]].unique().tolist())
    return out, {
        "category_missing_count": int(out["flag_category_missing"].sum()),
        "category_untranslated_count": int(out["flag_category_untranslated"].sum()),
        "untranslated_category_names": untranslated_names,
        "weight_le_zero_count": int(out["flag_weight_le_zero"].sum()),
        "source_typo_columns_preserved": [c for c in out.columns if "lenght" in c.lower()],
    }


def apply_category_translation_rules(
    df: pd.DataFrame, products_df: pd.DataFrame | None = None
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Audit translation coverage without inventing missing English labels."""
    out = df.copy()
    known_pt = set(out["product_category_name"].astype("string").dropna().unique())
    unmatched: list[str] = []
    if products_df is not None and "product_category_name" in products_df.columns:
        prod_pt = set(products_df["product_category_name"].astype("string").dropna().unique())
        unmatched = sorted(prod_pt - known_pt)
    return out, {
        "translation_pairs_count": int(len(out)),
        "unmatched_product_categories": unmatched,
    }
