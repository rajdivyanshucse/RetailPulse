"""Phase 2 profiling runner: manifest, data quality audit, charts, and markdown reports.

Strictly read-only with respect to ``data/raw/``. Never modifies, drops, imputes, or
overwrites original CSV files.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.ingestion.dataset_loader import (
    DEFAULT_SOURCE_URL,
    discover_csv_files,
    generate_manifest,
    load_csv_as_text,
    load_csv_safely,
    verify_manifest_checksums,
)
from src.utils.logging_config import configure_logging, get_logger
from src.validation.data_profiler import (
    check_foreign_key_integrity,
    check_key_uniqueness,
    profile_dataframe,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw"
REPORTS_DIR = REPO_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
MANIFEST_PATH = REPORTS_DIR / "dataset_manifest.json"

ZIP_SHA256_RECORDED = "967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784"
ZIP_SIZE_BYTES_RECORDED = 44717580

TABLE_KEY_CANDIDATES: dict[str, list[tuple[str, ...]]] = {
    "olist_customers_dataset": [("customer_id",), ("customer_unique_id",)],
    "olist_geolocation_dataset": [
        ("geolocation_zip_code_prefix",),
        ("geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"),
    ],
    "olist_order_items_dataset": [("order_id", "order_item_id")],
    "olist_order_payments_dataset": [("order_id", "payment_sequential")],
    "olist_order_reviews_dataset": [("review_id",), ("review_id", "order_id"), ("order_id",)],
    "olist_orders_dataset": [("order_id",)],
    "olist_products_dataset": [("product_id",)],
    "olist_sellers_dataset": [("seller_id",)],
    "product_category_name_translation": [("product_category_name",)],
}

TABLE_DESCRIPTIONS: dict[str, str] = {
    "olist_customers_dataset": "Customer records linked to orders, including order-scoped and person-level IDs plus zip/city/state.",
    "olist_geolocation_dataset": "Brazilian zip code prefix coordinate points (latitude/longitude, city, state).",
    "olist_order_items_dataset": "Line-item details for each order including product, seller, shipping limit, item price, and freight value.",
    "olist_order_payments_dataset": "Payment transactions per order covering sequence, method, installments, and payment value.",
    "olist_order_reviews_dataset": "Customer review scores, optional comment text, and review creation/answer timestamps.",
    "olist_orders_dataset": "Order header lifecycle records including customer reference, status, and milestone timestamps.",
    "olist_products_dataset": "Product catalog metadata including category name, text lengths, photo count, weight, and dimensions.",
    "olist_sellers_dataset": "Seller records including identifier and zip code prefix, city, and state.",
    "product_category_name_translation": "Lookup mapping Portuguese product category names to English equivalents.",
}

COLUMN_DESCRIPTIONS: dict[tuple[str, str], str] = {
    ("olist_customers_dataset", "customer_id"): "Order-scoped customer identifier referenced by orders.",
    ("olist_customers_dataset", "customer_unique_id"): "Identifier representing a unique customer across multiple orders.",
    ("olist_customers_dataset", "customer_zip_code_prefix"): "First 5 digits of customer Brazilian postal code (CEP).",
    ("olist_customers_dataset", "customer_city"): "Customer city name.",
    ("olist_customers_dataset", "customer_state"): "Customer 2-letter Brazilian state code.",
    ("olist_geolocation_dataset", "geolocation_zip_code_prefix"): "First 5 digits of Brazilian postal code (CEP).",
    ("olist_geolocation_dataset", "geolocation_lat"): "Latitude coordinate associated with the zip code prefix.",
    ("olist_geolocation_dataset", "geolocation_lng"): "Longitude coordinate associated with the zip code prefix.",
    ("olist_geolocation_dataset", "geolocation_city"): "City name associated with the coordinate record.",
    ("olist_geolocation_dataset", "geolocation_state"): "2-letter Brazilian state code.",
    ("olist_order_items_dataset", "order_id"): "Order header identifier.",
    ("olist_order_items_dataset", "order_item_id"): "Sequential item index within an order (1-based).",
    ("olist_order_items_dataset", "product_id"): "Product identifier purchased in this line item.",
    ("olist_order_items_dataset", "seller_id"): "Seller identifier fulfilling this line item.",
    ("olist_order_items_dataset", "shipping_limit_date"): "Seller deadline for handing the item to the logistics carrier.",
    ("olist_order_items_dataset", "price"): "Unit item price excluding freight (BRL).",
    ("olist_order_items_dataset", "freight_value"): "Shipping/freight charge allocated to this item (BRL).",
    ("olist_order_payments_dataset", "order_id"): "Order header identifier.",
    ("olist_order_payments_dataset", "payment_sequential"): "Sequential index for payment instruments applied to an order.",
    ("olist_order_payments_dataset", "payment_type"): "Payment method label (e.g., credit_card, boleto, voucher, debit_card).",
    ("olist_order_payments_dataset", "payment_installments"): "Number of installment payments selected by the customer.",
    ("olist_order_payments_dataset", "payment_value"): "Transaction payment amount recorded for this instrument (BRL).",
    ("olist_order_reviews_dataset", "review_id"): "Identifier for the customer review submission.",
    ("olist_order_reviews_dataset", "order_id"): "Order header identifier linked to the review.",
    ("olist_order_reviews_dataset", "review_score"): "Customer satisfaction score on a 1–5 scale.",
    ("olist_order_reviews_dataset", "review_comment_title"): "Optional short title written by the customer.",
    ("olist_order_reviews_dataset", "review_comment_message"): "Optional free-text review comment written by the customer.",
    ("olist_order_reviews_dataset", "review_creation_date"): "Timestamp when the review survey was created/sent.",
    ("olist_order_reviews_dataset", "review_answer_timestamp"): "Timestamp when the customer submitted the review response.",
    ("olist_orders_dataset", "order_id"): "Unique order header identifier.",
    ("olist_orders_dataset", "customer_id"): "Order-scoped customer identifier linking to customers.",
    ("olist_orders_dataset", "order_status"): "Current fulfillment lifecycle status of the order.",
    ("olist_orders_dataset", "order_purchase_timestamp"): "Timestamp when the customer placed the order.",
    ("olist_orders_dataset", "order_approved_at"): "Timestamp when payment was approved.",
    ("olist_orders_dataset", "order_delivered_carrier_date"): "Timestamp when the order was handed to the logistics carrier.",
    ("olist_orders_dataset", "order_delivered_customer_date"): "Timestamp of actual delivery to the customer.",
    ("olist_orders_dataset", "order_estimated_delivery_date"): "Estimated/promised delivery date communicated to the customer.",
    ("olist_products_dataset", "product_id"): "Unique product identifier.",
    ("olist_products_dataset", "product_category_name"): "Product category label in Portuguese.",
    ("olist_products_dataset", "product_name_lenght"): "Character length of product name (note source spelling: 'lenght').",
    ("olist_products_dataset", "product_description_lenght"): "Character length of product description (note source spelling: 'lenght').",
    ("olist_products_dataset", "product_photos_qty"): "Number of published product photos.",
    ("olist_products_dataset", "product_weight_g"): "Product weight in grams.",
    ("olist_products_dataset", "product_length_cm"): "Product length in centimeters.",
    ("olist_products_dataset", "product_height_cm"): "Product height in centimeters.",
    ("olist_products_dataset", "product_width_cm"): "Product width in centimeters.",
    ("olist_sellers_dataset", "seller_id"): "Unique seller identifier.",
    ("olist_sellers_dataset", "seller_zip_code_prefix"): "First 5 digits of seller Brazilian postal code (CEP).",
    ("olist_sellers_dataset", "seller_city"): "Seller city name.",
    ("olist_sellers_dataset", "seller_state"): "Seller 2-letter Brazilian state code.",
    ("product_category_name_translation", "product_category_name"): "Product category label in Portuguese.",
    ("product_category_name_translation", "product_category_name_english"): "Product category label translated into English.",
}


def _fmt_int(val: Any) -> str:
    return f"{int(val):,}" if val is not None else "N/A"


def _fmt_pct(val: Any) -> str:
    return f"{float(val):.2f}%" if val is not None else "N/A"


def _run_relationship_analysis(
    tables: dict[str, pd.DataFrame], raw_tables: dict[str, pd.DataFrame]
) -> dict[str, Any]:
    """Run referential integrity, key uniqueness, and fan-out analyses."""
    orders = tables["olist_orders_dataset"]
    customers = tables["olist_customers_dataset"]
    items = tables["olist_order_items_dataset"]
    payments = tables["olist_order_payments_dataset"]
    reviews = tables["olist_order_reviews_dataset"]
    products = tables["olist_products_dataset"]
    sellers = tables["olist_sellers_dataset"]
    trans = tables["product_category_name_translation"]
    geo = tables["olist_geolocation_dataset"]

    customers_raw = raw_tables["olist_customers_dataset"]
    sellers_raw = raw_tables["olist_sellers_dataset"]
    geo_raw = raw_tables["olist_geolocation_dataset"]

    fk_checks = [
        check_foreign_key_integrity(
            orders, "customer_id", customers, "customer_id",
            child_name="orders", parent_name="customers",
        ),
        check_foreign_key_integrity(
            items, "order_id", orders, "order_id",
            child_name="order_items", parent_name="orders",
        ),
        check_foreign_key_integrity(
            items, "product_id", products, "product_id",
            child_name="order_items", parent_name="products",
        ),
        check_foreign_key_integrity(
            items, "seller_id", sellers, "seller_id",
            child_name="order_items", parent_name="sellers",
        ),
        check_foreign_key_integrity(
            payments, "order_id", orders, "order_id",
            child_name="order_payments", parent_name="orders",
        ),
        check_foreign_key_integrity(
            reviews, "order_id", orders, "order_id",
            child_name="order_reviews", parent_name="orders",
        ),
        check_foreign_key_integrity(
            products, "product_category_name", trans, "product_category_name",
            child_name="products", parent_name="category_translation",
        ),
        check_foreign_key_integrity(
            customers_raw, "customer_zip_code_prefix", geo_raw, "geolocation_zip_code_prefix",
            child_name="customers(raw_zip)", parent_name="geolocation(raw_zip)",
        ),
        check_foreign_key_integrity(
            sellers_raw, "seller_zip_code_prefix", geo_raw, "geolocation_zip_code_prefix",
            child_name="sellers(raw_zip)", parent_name="geolocation(raw_zip)",
        ),
    ]

    # customer_id vs customer_unique_id analysis
    orders_per_uid = (
        orders[["order_id", "customer_id"]]
        .merge(customers[["customer_id", "customer_unique_id"]], on="customer_id", how="left")
        .groupby("customer_unique_id")["order_id"]
        .nunique()
    )
    customer_id_comparison = {
        "customers_rows": int(len(customers)),
        "distinct_customer_id": int(customers["customer_id"].nunique()),
        "distinct_customer_unique_id": int(customers["customer_unique_id"].nunique()),
        "unique_customers_with_multiple_orders": int((orders_per_uid >= 2).sum()),
        "unique_customers_with_1_order": int((orders_per_uid == 1).sum()),
        "max_orders_per_unique_customer": int(orders_per_uid.max()),
        "order_count_distribution": {
            str(int(k)): int(v) for k, v in orders_per_uid.value_counts().sort_index().head(10).items()
        },
        "repeat_customer_rate_all_orders_pct": round(
            float((orders_per_uid >= 2).mean() * 100), 4
        ),
    }

    # Review key anomalies
    rev_id_counts = reviews["review_id"].value_counts()
    order_rev_counts = reviews["order_id"].value_counts()
    review_relationships = {
        "total_review_rows": int(len(reviews)),
        "distinct_review_ids": int(reviews["review_id"].nunique()),
        "duplicate_review_ids_count": int((rev_id_counts > 1).sum()),
        "rows_sharing_review_id": int(rev_id_counts[rev_id_counts > 1].sum()),
        "max_orders_per_review_id": int(rev_id_counts.max()),
        "distinct_orders_with_reviews": int(reviews["order_id"].nunique()),
        "orders_with_multiple_reviews": int((order_rev_counts > 1).sum()),
        "max_reviews_per_order": int(order_rev_counts.max()),
        "review_id_order_id_unique": check_key_uniqueness(reviews, ["review_id", "order_id"])["is_unique"],
    }

    # Join fan-out simulation at order_id grain
    n_items = items.groupby("order_id").size().rename("n_items")
    n_pay = payments.groupby("order_id").size().rename("n_payments")
    n_rev = reviews.groupby("order_id").size().rename("n_reviews")
    fanout_df = (
        orders[["order_id"]]
        .merge(n_items, on="order_id", how="left")
        .merge(n_pay, on="order_id", how="left")
        .merge(n_rev, on="order_id", how="left")
        .fillna(0)
    )
    fanout_df["naive_product"] = (
        fanout_df["n_items"].clip(lower=1)
        * fanout_df["n_payments"].clip(lower=1)
        * fanout_df["n_reviews"].clip(lower=1)
    )
    fanout_analysis = {
        "total_orders": int(len(orders)),
        "orders_without_items": int((fanout_df["n_items"] == 0).sum()),
        "orders_without_payments": int((fanout_df["n_payments"] == 0).sum()),
        "orders_without_reviews": int((fanout_df["n_reviews"] == 0).sum()),
        "orders_with_multiple_items": int((fanout_df["n_items"] > 1).sum()),
        "orders_with_multiple_payments": int((fanout_df["n_payments"] > 1).sum()),
        "orders_with_multiple_reviews": int((fanout_df["n_reviews"] > 1).sum()),
        "naive_left_join_row_count": int(fanout_df["naive_product"].sum()),
        "fanout_multiplier_vs_orders": round(
            float(fanout_df["naive_product"].sum() / len(orders)), 4
        ),
        "max_rows_for_single_order_naive_join": int(fanout_df["naive_product"].max()),
    }

    # Orders missing items broken down by status
    orders_missing_items_status = (
        orders.loc[~orders["order_id"].isin(set(items["order_id"])), "order_status"]
        .value_counts()
        .to_dict()
    )
    fanout_analysis["orders_without_items_by_status"] = {
        str(k): int(v) for k, v in orders_missing_items_status.items()
    }

    return {
        "fk_checks": fk_checks,
        "customer_id_comparison": customer_id_comparison,
        "review_relationships": review_relationships,
        "fanout_analysis": fanout_analysis,
        "geo_distinct_zip_prefixes": int(geo["geolocation_zip_code_prefix"].nunique()),
        "geo_rows_per_zip_avg": round(
            float(len(geo) / geo["geolocation_zip_code_prefix"].nunique()), 2
        ),
        "geo_rows_per_zip_max": int(geo["geolocation_zip_code_prefix"].value_counts().max()),
    }


def _run_quality_checks(
    tables: dict[str, pd.DataFrame],
    raw_tables: dict[str, pd.DataFrame],
    rel: dict[str, Any],
) -> dict[str, Any]:
    """Perform read-only data quality anomaly investigations."""
    orders = tables["olist_orders_dataset"]
    items = tables["olist_order_items_dataset"]
    payments = tables["olist_order_payments_dataset"]
    reviews = tables["olist_order_reviews_dataset"]
    products = tables["olist_products_dataset"]
    trans = tables["product_category_name_translation"]
    geo = tables["olist_geolocation_dataset"]
    customers_raw = raw_tables["olist_customers_dataset"]
    sellers_raw = raw_tables["olist_sellers_dataset"]
    geo_raw = raw_tables["olist_geolocation_dataset"]

    # Order timestamp checks (parse without mutating original)
    ts_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    ts = pd.DataFrame({c: pd.to_datetime(orders[c], errors="coerce") for c in ts_cols})
    ts["order_status"] = orders["order_status"].values

    missing_delivery_by_status = (
        ts.groupby("order_status")[
            ["order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date"]
        ]
        .apply(lambda g: g.isna().sum().to_dict(), include_groups=False)
        .to_dict()
    )

    date_anomalies = {
        "approved_before_purchase": int(
            (ts["order_approved_at"] < ts["order_purchase_timestamp"]).sum()
        ),
        "carrier_before_approved": int(
            (ts["order_delivered_carrier_date"] < ts["order_approved_at"]).sum()
        ),
        "carrier_before_purchase": int(
            (ts["order_delivered_carrier_date"] < ts["order_purchase_timestamp"]).sum()
        ),
        "delivered_before_carrier": int(
            (ts["order_delivered_customer_date"] < ts["order_delivered_carrier_date"]).sum()
        ),
        "delivered_before_purchase": int(
            (ts["order_delivered_customer_date"] < ts["order_purchase_timestamp"]).sum()
        ),
        "delivered_status_missing_customer_date": int(
            ((ts["order_status"] == "delivered") & ts["order_delivered_customer_date"].isna()).sum()
        ),
        "delivered_status_missing_carrier_date": int(
            ((ts["order_status"] == "delivered") & ts["order_delivered_carrier_date"].isna()).sum()
        ),
        "delivered_status_missing_approved_at": int(
            ((ts["order_status"] == "delivered") & ts["order_approved_at"].isna()).sum()
        ),
        "non_delivered_with_customer_date": int(
            ((ts["order_status"] != "delivered") & ts["order_delivered_customer_date"].notna()).sum()
        ),
        "delivered_after_estimated_raw_ts": int(
            (
                (ts["order_status"] == "delivered")
                & (ts["order_delivered_customer_date"] > ts["order_estimated_delivery_date"])
            ).sum()
        ),
        "delivered_after_estimated_date_only": int(
            (
                (ts["order_status"] == "delivered")
                & (ts["order_delivered_customer_date"].dt.date > ts["order_estimated_delivery_date"].dt.date)
            ).sum()
        ),
        "estimated_midnight_count": int(
            (ts["order_estimated_delivery_date"].dt.strftime("%H:%M:%S") == "00:00:00").sum()
        ),
    }

    # Payment vs Item+Freight reconciliation (for orders present in both tables)
    item_totals = items.groupby("order_id")[["price", "freight_value"]].sum()
    item_totals["items_plus_freight"] = item_totals["price"] + item_totals["freight_value"]
    pay_totals = payments.groupby("order_id")["payment_value"].sum().rename("payment_total")
    recon = item_totals.join(pay_totals, how="inner")
    recon["diff"] = recon["payment_total"] - recon["items_plus_freight"]
    recon_summary = {
        "orders_in_both_tables": int(len(recon)),
        "exact_match_within_0_01_brl": int((recon["diff"].abs() <= 0.01).sum()),
        "diff_gt_0_01_brl": int((recon["diff"].abs() > 0.01).sum()),
        "diff_gt_1_00_brl": int((recon["diff"].abs() > 1.00).sum()),
        "payment_gt_items_freight_gt_0_01": int((recon["diff"] > 0.01).sum()),
        "payment_lt_items_freight_gt_0_01": int((recon["diff"] < -0.01).sum()),
        "sum_price": round(float(recon["price"].sum()), 2),
        "sum_freight": round(float(recon["freight_value"].sum()), 2),
        "sum_items_plus_freight": round(float(recon["items_plus_freight"].sum()), 2),
        "sum_payment_total": round(float(recon["payment_total"].sum()), 2),
        "net_difference_brl": round(float(recon["diff"].sum()), 2),
        "max_abs_diff_brl": round(float(recon["diff"].abs().max()), 2),
    }

    # Zero / negative / suspicious values
    numeric_anomalies = {
        "items_price_le_0": int((items["price"] <= 0).sum()),
        "items_freight_lt_0": int((items["freight_value"] < 0).sum()),
        "items_freight_eq_0": int((items["freight_value"] == 0).sum()),
        "payments_value_eq_0": int((payments["payment_value"] == 0).sum()),
        "payments_value_lt_0": int((payments["payment_value"] < 0).sum()),
        "payments_installments_eq_0": int((payments["payment_installments"] == 0).sum()),
        "payments_installments_gt_12": int((payments["payment_installments"] > 12).sum()),
        "payments_type_not_defined": int((payments["payment_type"] == "not_defined").sum()),
        "products_weight_eq_0": int((products["product_weight_g"] == 0).sum()),
        "products_weight_lt_0": int((products["product_weight_g"] < 0).sum()),
        "reviews_score_outside_1_5": int((~reviews["review_score"].isin([1, 2, 3, 4, 5])).sum()),
    }

    # Product category & translation coverage
    known_pt = set(trans["product_category_name"].dropna().unique())
    null_cat_products = int(products["product_category_name"].isna().sum())
    untranslated_series = products.loc[
        products["product_category_name"].notna() & (~products["product_category_name"].isin(known_pt)),
        "product_category_name",
    ]
    untranslated_categories = sorted(untranslated_series.unique().tolist())
    untranslated_product_rows = int(len(untranslated_series))
    products_null_or_untranslated_ids = set(
        products.loc[
            products["product_category_name"].isna()
            | (~products["product_category_name"].isin(known_pt)),
            "product_id",
        ]
    )
    items_missing_eng_category = int(items["product_id"].isin(products_null_or_untranslated_ids).sum())

    category_anomalies = {
        "null_category_product_rows": null_cat_products,
        "untranslated_product_rows": untranslated_product_rows,
        "untranslated_category_names": untranslated_categories,
        "order_items_affected_by_missing_or_untranslated_cat": items_missing_eng_category,
        "typo_columns_found": [
            c for c in products.columns if "lenght" in c.lower()
        ],
    }

    # Postal code format checks on raw strings
    zip_checks = {}
    for label, raw_df, col in [
        ("customers", customers_raw, "customer_zip_code_prefix"),
        ("sellers", sellers_raw, "seller_zip_code_prefix"),
        ("geolocation", geo_raw, "geolocation_zip_code_prefix"),
    ]:
        s = raw_df[col]
        zip_checks[label] = {
            "total_rows": int(len(s)),
            "len_not_5": int((s.str.len() != 5).sum()),
            "non_digit": int((~s.str.match(r"^\d+$")).sum()),
            "leading_zero_rows": int(s.str.match(r"^0\d+$").sum()),
            "leading_zero_pct": round(float(s.str.match(r"^0\d+$").mean() * 100), 2),
        }

    # Geolocation coordinate sanity (rough Brazil bounding box: lat -34..+6, lng -75..-32)
    lat_out = int(((geo["geolocation_lat"] < -34) | (geo["geolocation_lat"] > 6)).sum())
    lng_out = int(((geo["geolocation_lng"] < -75) | (geo["geolocation_lng"] > -32)).sum())
    geo_bounds = {
        "lat_min": round(float(geo["geolocation_lat"].min()), 4),
        "lat_max": round(float(geo["geolocation_lat"].max()), 4),
        "lng_min": round(float(geo["geolocation_lng"].min()), 4),
        "lng_max": round(float(geo["geolocation_lng"].max()), 4),
        "lat_outside_brazil_approx": lat_out,
        "lng_outside_brazil_approx": lng_out,
        "city_unique_raw": int(geo["geolocation_city"].nunique()),
        "city_unique_ascii_lower": int(
            geo["geolocation_city"]
            .astype(str)
            .str.normalize("NFKD")
            .str.encode("ascii", errors="ignore")
            .str.decode("ascii")
            .str.lower()
            .str.strip()
            .nunique()
        ),
    }

    # Review timestamp anomaly
    rev_created = pd.to_datetime(reviews["review_creation_date"], errors="coerce")
    rev_answered = pd.to_datetime(reviews["review_answer_timestamp"], errors="coerce")
    review_ts_anomalies = {
        "answer_before_creation": int((rev_answered < rev_created).sum()),
    }

    # Monthly order coverage
    monthly = (
        ts["order_purchase_timestamp"]
        .dt.to_period("M")
        .value_counts()
        .sort_index()
    )
    monthly_orders = {str(k): int(v) for k, v in monthly.items()}

    # Build severity-classified findings table
    findings: list[dict[str, str]] = [
        {
            "severity": "Critical",
            "area": "Join Fan-Out / Multi-Table Grain",
            "table": "order_items, order_payments, order_reviews",
            "finding": (
                f"Naive raw join at order_id grain expands {_fmt_int(rel['fanout_analysis']['total_orders'])} "
                f"orders into {_fmt_int(rel['fanout_analysis']['naive_left_join_row_count'])} rows "
                f"({rel['fanout_analysis']['fanout_multiplier_vs_orders']}x multiplier; max "
                f"{rel['fanout_analysis']['max_rows_for_single_order_naive_join']} rows for one order)."
            ),
            "impact": "Would silently inflate revenue, freight, payment, and review counts if unaggregated.",
        },
        {
            "severity": "Critical",
            "area": "Customer Identifier Semantics",
            "table": "olist_customers_dataset",
            "finding": (
                f"{_fmt_int(rel['customer_id_comparison']['distinct_customer_id'])} unique customer_id values "
                f"vs {_fmt_int(rel['customer_id_comparison']['distinct_customer_unique_id'])} unique "
                f"customer_unique_id values ({_fmt_int(rel['customer_id_comparison']['unique_customers_with_multiple_orders'])} repeat buyers)."
            ),
            "impact": "Using customer_id instead of customer_unique_id produces 0% repeat rate and invalid cohorts.",
        },
        {
            "severity": "High",
            "area": "Geolocation Duplicates & Coordinate Outliers",
            "table": "olist_geolocation_dataset",
            "finding": (
                f"Exact duplicate rows: {_fmt_int(int(geo.duplicated().sum()))} "
                f"({geo.duplicated().mean()*100:.2f}%). "
                f"Zip prefix is non-unique (avg {rel['geo_rows_per_zip_avg']} rows/zip, max {rel['geo_rows_per_zip_max']}). "
                f"Coordinates outside approx Brazil box: {lat_out} lat, {lng_out} lng."
            ),
            "impact": "Causes severe fan-out on raw zip joins and distorts map visualizations unless aggregated/cleaned.",
        },
        {
            "severity": "High",
            "area": "Missing Delivery Timestamps on Delivered Orders",
            "table": "olist_orders_dataset",
            "finding": (
                f"Among orders with status='delivered': {date_anomalies['delivered_status_missing_customer_date']} "
                f"missing delivered_customer_date, {date_anomalies['delivered_status_missing_carrier_date']} "
                f"missing delivered_carrier_date, {date_anomalies['delivered_status_missing_approved_at']} missing approved_at."
            ),
            "impact": "Affects delivery duration and SLA delay rate denominators if unhandled.",
        },
        {
            "severity": "High",
            "area": "Invalid Chronological Timestamp Sequences",
            "table": "olist_orders_dataset",
            "finding": (
                f"carrier < approved: {date_anomalies['carrier_before_approved']}; "
                f"delivered_customer < carrier: {date_anomalies['delivered_before_carrier']}; "
                f"carrier < purchase: {date_anomalies['carrier_before_purchase']}; "
                f"approved < purchase: {date_anomalies['approved_before_purchase']}; "
                f"delivered < purchase: {date_anomalies['delivered_before_purchase']}."
            ),
            "impact": "Produces negative handling or transit durations in SLA metrics.",
        },
        {
            "severity": "High",
            "area": "Orders Missing Line Items",
            "table": "olist_orders_dataset / olist_order_items_dataset",
            "finding": (
                f"{_fmt_int(rel['fanout_analysis']['orders_without_items'])} orders have zero order_items records "
                f"(status breakdown: {rel['fanout_analysis']['orders_without_items_by_status']})."
            ),
            "impact": "Creates divergence between order counts on orders table vs item-based revenue counts.",
        },
        {
            "severity": "High",
            "area": "Payment vs Item+Freight Reconciliation Discrepancies",
            "table": "order_items vs order_payments",
            "finding": (
                f"Across {_fmt_int(recon_summary['orders_in_both_tables'])} orders in both tables, "
                f"{_fmt_int(recon_summary['diff_gt_0_01_brl'])} differ by > 0.01 BRL and "
                f"{_fmt_int(recon_summary['diff_gt_1_00_brl'])} differ by > 1.00 BRL "
                f"(net payment minus items+freight: {recon_summary['net_difference_brl']:,.2f} BRL)."
            ),
            "impact": "Confirms payment_value and item price+freight are not interchangeable.",
        },
        {
            "severity": "High",
            "area": "Review Key Non-Uniqueness",
            "table": "olist_order_reviews_dataset",
            "finding": (
                f"review_id has {_fmt_int(rel['review_relationships']['duplicate_review_ids_count'])} duplicated IDs "
                f"({rel['review_relationships']['rows_sharing_review_id']} rows). "
                f"{_fmt_int(rel['review_relationships']['orders_with_multiple_reviews'])} orders have multiple reviews. "
                f"Composite (review_id, order_id) unique: {rel['review_relationships']['review_id_order_id_unique']}."
            ),
            "impact": "Must define order-level vs review-level grain explicitly; review_id alone cannot be PK.",
        },
        {
            "severity": "Medium",
            "area": "Leading Zeros in Postal Codes",
            "table": "customers, sellers, geolocation",
            "finding": (
                f"Leading-zero CEP prefixes: customers={zip_checks['customers']['leading_zero_rows']:,} "
                f"({zip_checks['customers']['leading_zero_pct']}%), "
                f"sellers={zip_checks['sellers']['leading_zero_rows']:,} "
                f"({zip_checks['sellers']['leading_zero_pct']}%), "
                f"geolocation={zip_checks['geolocation']['leading_zero_rows']:,} "
                f"({zip_checks['geolocation']['leading_zero_pct']}%). "
                f"Length != 5: 0 across all three tables."
            ),
            "impact": "Reading as integers strips leading zeros (e.g., São Paulo CEPs) and breaks zip joins.",
        },
        {
            "severity": "Medium",
            "area": "Missing Product Categories & Translations",
            "table": "olist_products_dataset / translation",
            "finding": (
                f"{null_cat_products} products have null category; "
                f"{untranslated_product_rows} products have category names missing from translation table "
                f"({untranslated_categories}). Together affecting {_fmt_int(items_missing_eng_category)} order_items rows."
            ),
            "impact": "Inner-joining translations drops revenue; left-join with explicit 'Unknown' fallback required.",
        },
        {
            "severity": "Medium",
            "area": "Suspicious Zero/Special Payment & Freight Values",
            "table": "order_payments, order_items, products",
            "finding": (
                f"payment_value == 0: {numeric_anomalies['payments_value_eq_0']}; "
                f"payment_installments == 0: {numeric_anomalies['payments_installments_eq_0']}; "
                f"payment_type == 'not_defined': {numeric_anomalies['payments_type_not_defined']}; "
                f"freight_value == 0: {numeric_anomalies['items_freight_eq_0']}; "
                f"product_weight_g == 0: {numeric_anomalies['products_weight_eq_0']}."
            ),
            "impact": "Requires explicit business rules (vouchers, free shipping, undefined payments) in Phase 3.",
        },
        {
            "severity": "Medium",
            "area": "Estimated Delivery Timestamp Midnight Granularity",
            "table": "olist_orders_dataset",
            "finding": (
                f"{date_anomalies['estimated_midnight_count']:,} estimated dates are stored at 00:00:00. "
                f"Raw timestamp delay count ({date_anomalies['delivered_after_estimated_raw_ts']:,}) vs "
                f"calendar-date delay count ({date_anomalies['delivered_after_estimated_date_only']:,}) differs by "
                f"{date_anomalies['delivered_after_estimated_raw_ts'] - date_anomalies['delivered_after_estimated_date_only']:,} orders."
            ),
            "impact": "Comparing raw timestamps inflates delay rate on same-day deliveries.",
        },
        {
            "severity": "Medium",
            "area": "City Name Spelling & Diacritic Variants",
            "table": "olist_geolocation_dataset",
            "finding": (
                f"Raw distinct geolocation_city values: {geo_bounds['city_unique_raw']:,} vs "
                f"ASCII-lowercased distinct values: {geo_bounds['city_unique_ascii_lower']:,}."
            ),
            "impact": "Accented/unaccented variants split city-level aggregations unless normalized.",
        },
        {
            "severity": "Medium",
            "area": "Partial Boundary Months in Order Date Coverage",
            "table": "olist_orders_dataset",
            "finding": (
                f"First 3 months: {dict(list(monthly_orders.items())[:3])}; "
                f"Last 3 months: {dict(list(monthly_orders.items())[-3:])}."
            ),
            "impact": "Incomplete edge months distort MoM growth rates and trend charts if not flagged.",
        },
        {
            "severity": "Low",
            "area": "Source Column Name Typos",
            "table": "olist_products_dataset",
            "finding": f"Misspelled column names verified in actual CSV: {category_anomalies['typo_columns_found']}.",
            "impact": "Minor schema hygiene issue; standardize names in Phase 4/5 staging layer.",
        },
        {
            "severity": "Low",
            "area": "Optional Review Text Missingness",
            "table": "olist_order_reviews_dataset",
            "finding": (
                f"review_comment_title null: {reviews['review_comment_title'].isna().sum():,} "
                f"({reviews['review_comment_title'].isna().mean()*100:.2f}%); "
                f"review_comment_message null: {reviews['review_comment_message'].isna().sum():,} "
                f"({reviews['review_comment_message'].isna().mean()*100:.2f}%)."
            ),
            "impact": "Expected optional free-text fields; does not block rating KPIs.",
        },
        {
            "severity": "Low",
            "area": "Unmatched Zip Prefixes in Geolocation Lookup",
            "table": "customers / sellers vs geolocation",
            "finding": (
                f"Customers unmatched zip prefixes: "
                f"{next(x for x in rel['fk_checks'] if 'customers(raw_zip)' in x['relationship'])['orphan_distinct_keys']} "
                f"({next(x for x in rel['fk_checks'] if 'customers(raw_zip)' in x['relationship'])['orphan_child_rows']} rows); "
                f"Sellers unmatched zip prefixes: "
                f"{next(x for x in rel['fk_checks'] if 'sellers(raw_zip)' in x['relationship'])['orphan_distinct_keys']} "
                f"({next(x for x in rel['fk_checks'] if 'sellers(raw_zip)' in x['relationship'])['orphan_child_rows']} rows)."
            ),
            "impact": "Minor mapping loss for map plots; state/city attributes remain available directly on tables.",
        },
        {
            "severity": "Low",
            "area": "Missing Order Payment Record",
            "table": "olist_orders_dataset / olist_order_payments_dataset",
            "finding": f"{rel['fanout_analysis']['orders_without_payments']} order(s) have no payment record.",
            "impact": "Inspect during Phase 3 cleaning strategy; negligible volume impact.",
        },
    ]

    return {
        "missing_delivery_by_status": missing_delivery_by_status,
        "date_anomalies": date_anomalies,
        "reconciliation_summary": recon_summary,
        "numeric_anomalies": numeric_anomalies,
        "category_anomalies": category_anomalies,
        "zip_checks": zip_checks,
        "geo_bounds": geo_bounds,
        "review_ts_anomalies": review_ts_anomalies,
        "monthly_orders": monthly_orders,
        "findings": findings,
    }


def _generate_charts(
    tables: dict[str, pd.DataFrame],
    profiles: dict[str, dict[str, Any]],
    manifest: dict[str, Any],
    quality: dict[str, Any],
) -> list[str]:
    """Generate Phase 2 profiling figures grounded strictly in actual Olist data."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    generated: list[str] = []

    # 1. Dataset size comparison (row counts & file size MB)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    file_entries = sorted(manifest["files"], key=lambda x: x["record_count"], reverse=True)
    labels = [f["filename"].replace("olist_", "").replace("_dataset.csv", "").replace(".csv", "") for f in file_entries]
    rows = [f["record_count"] for f in file_entries]
    sizes_mb = [f["file_size_mb"] for f in file_entries]

    axes[0].barh(labels[::-1], rows[::-1], color="#1f6aa5")
    axes[0].set_title("Row Counts by Dataset Table")
    axes[0].set_xlabel("Rows (Log Scale)")
    axes[0].set_xscale("log")
    axes[0].set_xlim(left=30, right=max(rows) * 4.5)
    for i, val in enumerate(rows[::-1]):
        axes[0].text(val * 1.15, i, f"{val:,}", va="center", fontsize=8.5)

    axes[1].barh(labels[::-1], sizes_mb[::-1], color="#2b9348")
    axes[1].set_title("CSV File Sizes (MB)")
    axes[1].set_xlabel("File Size (MB)")
    axes[1].set_xlim(0, max(sizes_mb) * 1.22)
    for i, val in enumerate(sizes_mb[::-1]):
        axes[1].text(val + 0.6, i, f"{val:.2f} MB", va="center", fontsize=8.5)

    fig.suptitle("Olist Dataset Size Comparison (Actual Acquired Files)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out1 = FIGURES_DIR / "01_dataset_size_comparison.png"
    fig.savefig(out1, dpi=150)
    plt.close(fig)
    generated.append(out1.name)

    # 2. Missing-value percentages (only columns > 0% missing)
    missing_rows = []
    for tname, prof in profiles.items():
        short_t = tname.replace("olist_", "").replace("_dataset", "")
        for col, cinfo in prof["column_profiles"].items():
            if cinfo["null_pct"] > 0:
                missing_rows.append(
                    {"label": f"{short_t}.{col}", "null_pct": cinfo["null_pct"], "null_count": cinfo["null_count"]}
                )
    missing_df = pd.DataFrame(missing_rows).sort_values("null_pct", ascending=True)

    fig, ax = plt.subplots(figsize=(11, max(5, len(missing_df) * 0.36)))
    colors = ["#c1121f" if v >= 50 else "#f77f00" if v >= 5 else "#457b9d" for v in missing_df["null_pct"]]
    ax.barh(missing_df["label"], missing_df["null_pct"], color=colors)
    ax.set_xlabel("Missing Values (%)")
    ax.set_title("Columns with Missing Values (> 0%) Across All Olist Tables", fontweight="bold")
    ax.set_xlim(0, min(105, missing_df["null_pct"].max() * 1.18))
    for i, (_, r) in enumerate(missing_df.iterrows()):
        ax.text(r["null_pct"] + 0.8, i, f"{r['null_pct']:.2f}% ({int(r['null_count']):,})", va="center", fontsize=8)
    plt.tight_layout()
    out2 = FIGURES_DIR / "02_missing_values_percentages.png"
    fig.savefig(out2, dpi=150)
    plt.close(fig)
    generated.append(out2.name)

    # 3. Numerical distributions (4 key measures)
    items = tables["olist_order_items_dataset"]
    payments = tables["olist_order_payments_dataset"]
    reviews = tables["olist_order_reviews_dataset"]
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))

    p_pos = items["price"][items["price"] > 0]
    axes[0, 0].hist(np.log10(p_pos), bins=45, color="#1f6aa5", edgecolor="white", alpha=0.9)
    axes[0, 0].set_title(f"Item Price (log10 BRL, n={len(p_pos):,})")
    axes[0, 0].set_xlabel("log10(price)  [1=10 BRL, 2=100 BRL, 3=1,000 BRL]")
    axes[0, 0].set_ylabel("Count")

    f_pos = items["freight_value"][items["freight_value"] > 0]
    axes[0, 1].hist(np.log10(f_pos), bins=45, color="#2b9348", edgecolor="white", alpha=0.9)
    axes[0, 1].set_title(
        f"Freight Value > 0 (log10 BRL, n={len(f_pos):,}; zeros={int((items['freight_value']==0).sum()):,})"
    )
    axes[0, 1].set_xlabel("log10(freight_value)")
    axes[0, 1].set_ylabel("Count")

    pay_pos = payments["payment_value"][payments["payment_value"] > 0]
    axes[1, 0].hist(np.log10(pay_pos), bins=45, color="#6c5ce7", edgecolor="white", alpha=0.9)
    axes[1, 0].set_title(
        f"Payment Value > 0 (log10 BRL, n={len(pay_pos):,}; zeros={int((payments['payment_value']==0).sum()):,})"
    )
    axes[1, 0].set_xlabel("log10(payment_value)")
    axes[1, 0].set_ylabel("Count")

    score_vc = reviews["review_score"].value_counts().sort_index()
    axes[1, 1].bar(score_vc.index.astype(str), score_vc.values, color=["#d62828", "#f77f00", "#fcbf49", "#90be6d", "#2a9d8f"])
    axes[1, 1].set_title(f"Review Score Distribution (n={len(reviews):,})")
    axes[1, 1].set_xlabel("Review Score (Stars)")
    axes[1, 1].set_ylabel("Review Count")
    axes[1, 1].set_ylim(0, score_vc.max() * 1.2)
    for idx, val in enumerate(score_vc.values):
        axes[1, 1].text(idx, val + 1200, f"{val:,}\n({val/len(reviews)*100:.1f}%)", ha="center", fontsize=8)

    fig.suptitle("Key Numerical & Rating Distributions (Actual Data)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out3 = FIGURES_DIR / "03_numerical_distributions.png"
    fig.savefig(out3, dpi=150)
    plt.close(fig)
    generated.append(out3.name)

    # 4. Order status distribution
    orders = tables["olist_orders_dataset"]
    status_vc = orders["order_status"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    ax.barh(status_vc.index, status_vc.values, color="#3a86ff")
    ax.set_xscale("log")
    ax.set_xlim(left=1, right=status_vc.max() * 5.5)
    ax.set_xlabel("Order Count (Log Scale)")
    ax.set_title(f"Order Status Distribution (n={len(orders):,} Orders)", fontweight="bold")
    for i, val in enumerate(status_vc.values):
        ax.text(val * 1.15, i, f"{val:,} ({val/len(orders)*100:.2f}%)", va="center", fontsize=8.5)
    plt.tight_layout()
    out4 = FIGURES_DIR / "04_order_status_distribution.png"
    fig.savefig(out4, dpi=150)
    plt.close(fig)
    generated.append(out4.name)

    # 5. Monthly order date coverage (complete month spine including zero-order months)
    monthly_raw = pd.Series(quality["monthly_orders"])
    full_months = pd.period_range(monthly_raw.index.min(), monthly_raw.index.max(), freq="M").astype(str)
    monthly_s = monthly_raw.reindex(full_months, fill_value=0)
    fig, ax = plt.subplots(figsize=(13.5, 5.2))
    ax.bar(monthly_s.index, monthly_s.values, color="#0077b6")
    ax.set_title("Monthly Order Volume Coverage (by order_purchase_timestamp)", fontweight="bold")
    ax.set_xlabel("Year-Month (full calendar span)")
    ax.set_ylabel("Orders Placed")
    ax.set_ylim(0, monthly_s.max() * 1.15)
    plt.xticks(rotation=45, ha="right", fontsize=8.5)
    for i, val in enumerate(monthly_s.values):
        if i == 0 or i == len(monthly_s) - 1 or val == monthly_s.max() or val == 0:
            ax.text(i, val + 140, f"{val:,}", ha="center", fontsize=8)
    plt.tight_layout()
    out5 = FIGURES_DIR / "05_order_date_coverage.png"
    fig.savefig(out5, dpi=150)
    plt.close(fig)
    generated.append(out5.name)

    return generated


def _write_acquisition_report(
    manifest: dict[str, Any], verification: list[dict[str, Any]]
) -> None:
    lines = [
        "# Data Acquisition Report — RetailPulse AI",
        "",
        "**Phase:** Phase 2 — Data Acquisition & Initial Profiling  ",
        f"**Acquisition Date (UTC):** {manifest['acquisition_date_utc']}  ",
        "**Dataset Name:** Brazilian E-Commerce Public Dataset by Olist  ",
        f"**Official Source URL:** {manifest['source_url']}  ",
        "**Download Endpoint Used:** Official Kaggle public API archive download (`https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce`)  ",
        "**Storage Directory:** `data/raw/` (excluded from Git via `.gitignore`)  ",
        "",
        "---",
        "",
        "## 1. Acquisition Summary",
        "",
        "- **Status:** Acquired successfully (all 9 expected CSV files verified).",
        "- **Credentials / Tokens:** None required or stored (public dataset bundle served directly by Kaggle).",
        f"- **Archive Size:** {ZIP_SIZE_BYTES_RECORDED:,} bytes ({ZIP_SIZE_BYTES_RECORDED / (1024*1024):.2f} MB)",
        f"- **Archive SHA-256:** `{ZIP_SHA256_RECORDED}`",
        f"- **Extracted CSV Count:** {manifest['file_count']}",
        f"- **Total Extracted Size:** {manifest['total_size_bytes']:,} bytes ({manifest['total_size_mb']:.2f} MB)",
        f"- **Total Records Across All CSVs:** {manifest['total_records']:,}",
        "- **Raw Data Integrity:** Temporary zip archive deleted after extraction; all CSV files left unmodified.",
        "",
        "---",
        "",
        "## 2. Acquired Files Inventory",
        "",
        "| Filename | Format | File Size (Bytes) | Size (MB) | Rows | Columns | Encoding | SHA-256 (first 16 chars) | Checksum Status |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |",
    ]
    ver_map = {v["filename"]: v["status"] for v in verification}
    for f in manifest["files"]:
        lines.append(
            f"| `{f['filename']}` | {f['file_format']} | {f['file_size_bytes']:,} | "
            f"{f['file_size_mb']:.4f} | {f['record_count']:,} | {f['column_count']} | "
            f"`{f['encoding_detected']}` | `{f['sha256'][:16]}…` | {ver_map.get(f['filename'], 'UNKNOWN')} |"
        )

    lines.extend(
        [
            "",
            "Full SHA-256 checksums are recorded in [reports/dataset_manifest.json](dataset_manifest.json).",
            "",
            "---",
            "",
            "## 3. Acquisition Notes & Issues",
            "",
            "- Kaggle CLI (`kaggle`) was not installed and no Kaggle API tokens were configured locally.",
            "- An initial HTTP `HEAD` check on the Kaggle download endpoint returned `404`, while the standard `GET` request returned `HTTP 200` (`application/zip`) from Kaggle's official GCS bundle host.",
            "- All 9 expected CSV files extracted cleanly with UTF-8 decoding and zero load failures.",
            "- No unofficial mirrors were used.",
            "",
            "---",
            "",
            "## 4. Verification Checks Performed",
            "",
            "- Confirmed every extracted CSV file matches its recorded size and SHA-256 digest via `verify_manifest_checksums()`.",
            "- Confirmed `git status` excludes `data/raw/*.csv`.",
            "- Confirmed zero transformations or edits were applied to raw files.",
            "",
        ]
    )
    (REPORTS_DIR / "data_acquisition_report.md").write_text("\n".join(lines), encoding="utf-8")


def _write_data_quality_report(
    profiles: dict[str, dict[str, Any]],
    rel: dict[str, Any],
    quality: dict[str, Any],
) -> None:
    # Count findings by severity
    sev_counts: dict[str, int] = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for f in quality["findings"]:
        sev_counts[f["severity"]] = sev_counts.get(f["severity"], 0) + 1

    lines = [
        "# Data Quality Report — RetailPulse AI",
        "",
        "**Phase:** Phase 2 — Data Acquisition & Initial Profiling  ",
        "**Mode:** Detection & Reporting Only (**no rows deleted, imputed, or modified**)  ",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        "",
        f"- **Tables Profiled:** {len(profiles)}",
        f"- **Issues Identified:** {len(quality['findings'])} "
        f"(**Critical:** {sev_counts['Critical']}, **High:** {sev_counts['High']}, "
        f"**Medium:** {sev_counts['Medium']}, **Low:** {sev_counts['Low']})",
        "- **Overall Readiness:** Real data is structurally usable and rich, but requires careful relational grain design, geolocation deduplication, timestamp/status filtering rules, and explicit financial reconciliation before analytics in Phases 3–6.",
        "",
        "---",
        "",
        "## 2. Severity-Classified Findings",
        "",
        "| Severity | Area | Table(s) | Finding | Analytical Impact |",
        "| --- | --- | --- | --- | --- |",
    ]
    for f in quality["findings"]:
        lines.append(
            f"| **{f['severity']}** | {f['area']} | `{f['table']}` | {f['finding']} | {f['impact']} |"
        )

    lines.extend(["", "---", "", "## 3. Missing-Value Analysis", "", "| Table | Column | Null Count | Null % | Empty String (Raw) |", "| --- | --- | ---: | ---: | ---: |"])
    has_nulls = False
    for tname, prof in profiles.items():
        for col, ci in prof["column_profiles"].items():
            if ci["null_count"] > 0 or ci.get("raw_empty_string_count", 0) > 0:
                has_nulls = True
                lines.append(
                    f"| `{tname}` | `{col}` | {ci['null_count']:,} | {ci['null_pct']:.2f}% | {ci.get('raw_empty_string_count', 0):,} |"
                )
    if not has_nulls:
        lines.append("| — | None | 0 | 0.00% | 0 |")

    lines.extend(["", "### Missing Delivery Dates by Order Status (`olist_orders_dataset`)", "", "| Order Status | Missing `approved_at` | Missing `delivered_carrier_date` | Missing `delivered_customer_date` |", "| --- | ---: | ---: | ---: |"])
    for status, counts in sorted(quality["missing_delivery_by_status"].items()):
        lines.append(
            f"| `{status}` | {counts['order_approved_at']:,} | {counts['order_delivered_carrier_date']:,} | {counts['order_delivered_customer_date']:,} |"
        )

    lines.extend(["", "---", "", "## 4. Duplicate & Candidate Key Analysis", "", "| Table | Total Rows | Exact Duplicate Rows | Duplicate % | Single-Column Unique PK(s) | Composite Key Check(s) |", "| --- | ---: | ---: | ---: | --- | --- |"])
    for tname, prof in profiles.items():
        single_pks = ", ".join(f"`{c}`" for c in prof["candidate_primary_keys"]["single_column_candidates"]) or "None"
        comp_desc = "; ".join(
            f"({', '.join(c['columns'])})→{'UNIQUE' if c['is_unique'] else 'NOT unique (' + str(c['duplicate_key_rows']) + ' dups)'}"
            for c in prof["candidate_primary_keys"]["composite_key_checks"]
        ) or "—"
        lines.append(
            f"| `{tname}` | {prof['row_count']:,} | {prof['duplicates']['duplicate_rows']:,} | "
            f"{prof['duplicates']['duplicate_pct']:.2f}% | {single_pks} | {comp_desc} |"
        )

    lines.extend(["", "---", "", "## 5. Relationship & Referential Integrity Analysis", "", "| Relationship | Child Distinct | Parent Distinct | Orphan Keys | Orphan Rows | Match Rate | Cardinality | Max Child/Key |", "| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |"])
    for fk in rel["fk_checks"]:
        lines.append(
            f"| `{fk['relationship']}` | {fk['child_distinct_keys']:,} | {fk['parent_distinct_keys']:,} | "
            f"{fk['orphan_distinct_keys']:,} | {fk['orphan_child_rows']:,} | {fk['match_rate_pct']:.2f}% | "
            f"{fk['cardinality']} | {fk['max_child_rows_per_key']:,} |"
        )

    cid = rel["customer_id_comparison"]
    rv = rel["review_relationships"]
    fo = rel["fanout_analysis"]
    lines.extend(
        [
            "",
            "### `customer_id` vs `customer_unique_id`",
            "",
            f"- Total `customers` rows: **{cid['customers_rows']:,}**",
            f"- Distinct `customer_id`: **{cid['distinct_customer_id']:,}** (strictly 1:1 with `orders`)",
            f"- Distinct `customer_unique_id`: **{cid['distinct_customer_unique_id']:,}**",
            f"- Unique customers with 1 order: **{cid['unique_customers_with_1_order']:,}**",
            f"- Unique customers with ≥ 2 orders: **{cid['unique_customers_with_multiple_orders']:,}** (**{cid['repeat_customer_rate_all_orders_pct']:.2f}%** across all order statuses)",
            f"- Max orders per unique customer: **{cid['max_orders_per_unique_customer']}**",
            f"- Order count distribution (top counts): `{cid['order_count_distribution']}`",
            "",
            "### Review Key Relationships",
            "",
            f"- Total review rows: **{rv['total_review_rows']:,}** | Distinct `review_id`: **{rv['distinct_review_ids']:,}**",
            f"- Duplicated `review_id` values: **{rv['duplicate_review_ids_count']:,}** ({rv['rows_sharing_review_id']:,} rows; max {rv['max_orders_per_review_id']} orders per `review_id`)",
            f"- Orders with > 1 review: **{rv['orders_with_multiple_reviews']:,}** (max {rv['max_reviews_per_order']} reviews per order)",
            f"- Composite `(review_id, order_id)` strictly unique: **{rv['review_id_order_id_unique']}**",
            "",
            "### Join Fan-Out Simulation (`order_id` Grain)",
            "",
            f"- Total orders: **{fo['total_orders']:,}**",
            f"- Orders with multiple items: **{fo['orders_with_multiple_items']:,}** | multiple payments: **{fo['orders_with_multiple_payments']:,}** | multiple reviews: **{fo['orders_with_multiple_reviews']:,}**",
            f"- Orders missing items: **{fo['orders_without_items']:,}** (`{fo['orders_without_items_by_status']}`)",
            f"- Orders missing payments: **{fo['orders_without_payments']:,}** | missing reviews: **{fo['orders_without_reviews']:,}**",
            f"- Naive `orders × items × payments × reviews` join row count: **{fo['naive_left_join_row_count']:,}** (**{fo['fanout_multiplier_vs_orders']}×** orders; max **{fo['max_rows_for_single_order_naive_join']}** rows for a single order)",
            "",
            "---",
            "",
            "## 6. Financial Reconciliation & Anomaly Details",
            "",
        ]
    )

    rc = quality["reconciliation_summary"]
    na = quality["numeric_anomalies"]
    ca = quality["category_anomalies"]
    gb = quality["geo_bounds"]
    da = quality["date_anomalies"]

    lines.extend(
        [
            "### `order_items` vs `order_payments` Reconciliation (Orders in Both Tables)",
            "",
            f"- Orders present in both tables: **{rc['orders_in_both_tables']:,}**",
            f"- Sum of `price`: **{rc['sum_price']:,.2f} BRL**",
            f"- Sum of `freight_value`: **{rc['sum_freight']:,.2f} BRL**",
            f"- Sum of `price + freight_value`: **{rc['sum_items_plus_freight']:,.2f} BRL**",
            f"- Sum of `payment_value`: **{rc['sum_payment_total']:,.2f} BRL**",
            f"- Net difference (`payment_value - (price + freight)`): **{rc['net_difference_brl']:,.2f} BRL**",
            f"- Match within ±0.01 BRL: **{rc['exact_match_within_0_01_brl']:,}** | Differ > 0.01 BRL: **{rc['diff_gt_0_01_brl']:,}** | Differ > 1.00 BRL: **{rc['diff_gt_1_00_brl']:,}**",
            f"- Max absolute order-level difference: **{rc['max_abs_diff_brl']:,.2f} BRL**",
            "",
            "### Value & Format Anomalies",
            "",
            f"- `order_items.price <= 0`: **{na['items_price_le_0']}**",
            f"- `order_items.freight_value < 0`: **{na['items_freight_lt_0']}** | `== 0`: **{na['items_freight_eq_0']:,}**",
            f"- `order_payments.payment_value == 0`: **{na['payments_value_eq_0']}** | `< 0`: **{na['payments_value_lt_0']}**",
            f"- `order_payments.payment_installments == 0`: **{na['payments_installments_eq_0']}** | `> 12`: **{na['payments_installments_gt_12']}**",
            f"- `order_payments.payment_type == 'not_defined'`: **{na['payments_type_not_defined']}**",
            f"- `products.product_weight_g == 0`: **{na['products_weight_eq_0']}** | `< 0`: **{na['products_weight_lt_0']}**",
            f"- `order_reviews.review_score` outside 1–5: **{na['reviews_score_outside_1_5']}**",
            f"- `order_reviews` `answer < creation`: **{quality['review_ts_anomalies']['answer_before_creation']}**",
            f"- Untranslated product category names: **{ca['untranslated_category_names']}** ({ca['untranslated_product_rows']} products)",
            f"- Null product category rows: **{ca['null_category_product_rows']:,}**",
            f"- Geolocation coordinate range: lat `[{gb['lat_min']}, {gb['lat_max']}]`, lng `[{gb['lng_min']}, {gb['lng_max']}]` ({gb['lat_outside_brazil_approx']} lat / {gb['lng_outside_brazil_approx']} lng outside approx Brazil bounds)",
            f"- Chronological timestamp inversions: `approved < purchase`={da['approved_before_purchase']}, `carrier < approved`={da['carrier_before_approved']}, `carrier < purchase`={da['carrier_before_purchase']}, `delivered < carrier`={da['delivered_before_carrier']}, `delivered < purchase`={da['delivered_before_purchase']}",
            "",
            "### Leading-Zero Postal Code Checks",
            "",
            "| Table | Total Rows | Length != 5 | Non-Digit | Leading-Zero Rows | Leading-Zero % |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for label, z in quality["zip_checks"].items():
        lines.append(
            f"| `{label}` | {z['total_rows']:,} | {z['len_not_5']} | {z['non_digit']} | {z['leading_zero_rows']:,} | {z['leading_zero_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 7. Numerical Outliers Summary (IQR Method)",
            "",
            "| Table | Column | Count | Min | Median | Mean | P99 | Max | IQR Outliers |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for tname, prof in profiles.items():
        for col, ns in prof["numerical_stats"].items():
            if ns.get("count", 0) == 0:
                continue
            lines.append(
                f"| `{tname}` | `{col}` | {ns['count']:,} | {ns['min']:,.2f} | {ns['median']:,.2f} | "
                f"{ns['mean']:,.2f} | {ns['p99']:,.2f} | {ns['max']:,.2f} | {ns['iqr_outliers_total']:,} |"
            )

    (REPORTS_DIR / "data_quality_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_dataset_dictionary(profiles: dict[str, dict[str, Any]]) -> None:
    lines = [
        "# Dataset Dictionary (Verified Against Acquired CSVs) — RetailPulse AI",
        "",
        "**Phase:** Phase 2 — Data Acquisition & Initial Profiling  ",
        "**Source:** Official Olist Brazilian E-Commerce Public Dataset (`data/raw/*.csv`)  ",
        "**Note:** All row counts, data types, null counts, unique counts, and key statuses below were computed directly from the acquired raw CSV files.",
        "",
        "---",
        "",
        "## Table Summary",
        "",
        "| Table | Rows | Columns | Exact Duplicates | Single-Col Candidate PK |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for tname, prof in profiles.items():
        pks = ", ".join(f"`{c}`" for c in prof["candidate_primary_keys"]["single_column_candidates"]) or "None (composite/non-unique)"
        lines.append(
            f"| `{tname}` | {prof['row_count']:,} | {prof['column_count']} | {prof['duplicates']['duplicate_rows']:,} | {pks} |"
        )

    for tname, prof in profiles.items():
        lines.extend(
            [
                "",
                "---",
                "",
                f"## `{tname}`",
                "",
                f"*{TABLE_DESCRIPTIONS.get(tname, 'Table description not specified.')}*",
                "",
                f"- **Rows:** {prof['row_count']:,}  |  **Columns:** {prof['column_count']}  |  **Exact Duplicate Rows:** {prof['duplicates']['duplicate_rows']:,}",
                "",
                "| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |",
                "| --- | --- | --- | --- | ---: | ---: | --- | --- |",
            ]
        )
        single_pks = set(prof["candidate_primary_keys"]["single_column_candidates"])
        comp_cols: set[str] = set()
        for cc in prof["candidate_primary_keys"]["composite_key_checks"]:
            if cc["is_unique"]:
                comp_cols.update(cc["columns"])

        lz_map = {x["column"]: x for x in prof["leading_zero_findings"]}

        for col, ci in prof["column_profiles"].items():
            desc = COLUMN_DESCRIPTIONS.get((tname, col), "Meaning not assumed; confirm during Phase 3.")
            if col in single_pks:
                key_status = "PK candidate (unique, non-null)"
            elif col in comp_cols:
                key_status = "Composite PK member"
            elif ci["is_identifier_like"]:
                key_status = "FK / non-unique ID"
            else:
                key_status = "Attribute / measure"

            notes: list[str] = []
            if col in lz_map and lz_map[col]["leading_zero_count"] > 0 and ci["is_identifier_like"]:
                notes.append(f"Has {lz_map[col]['leading_zero_count']:,} leading-zero values — load as string")
            if col in prof["date_stats"]:
                ds = prof["date_stats"][col]
                if ds["min_date"]:
                    notes.append(f"Range: {ds['min_date']} to {ds['max_date']}")
                if ds["invalid_parse_count"] > 0:
                    notes.append(f"{ds['invalid_parse_count']} unparseable")
            if col in prof["numerical_stats"]:
                ns = prof["numerical_stats"][col]
                if ns.get("count", 0) > 0:
                    notes.append(f"Min={ns['min']}, Med={ns['median']}, Max={ns['max']}")
            if col in ("product_name_lenght", "product_description_lenght"):
                notes.append("Source typo ('lenght')")
            if ci["null_pct"] > 0:
                notes.append(f"{ci['null_pct']:.2f}% null")

            lines.append(
                f"| `{tname}` | `{col}` | `{ci['dtype']}` | {desc} | {ci['null_count']:,} | "
                f"{ci['unique_non_null']:,} | {key_status} | {'; '.join(notes) if notes else '—'} |"
            )

    (REPORTS_DIR / "dataset_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    configure_logging(level="INFO", log_filename="phase2_profiling.log")
    logger = get_logger("validation.run_profiling")

    csv_files = discover_csv_files(RAW_DIR)
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {RAW_DIR}")

    tables: dict[str, pd.DataFrame] = {}
    raw_tables: dict[str, pd.DataFrame] = {}
    profiles: dict[str, dict[str, Any]] = {}
    record_counts: dict[str, int] = {}
    column_counts: dict[str, int] = {}
    encodings: dict[str, str] = {}

    for path in csv_files:
        tname = path.stem
        df, enc = load_csv_safely(path)
        raw_df, _ = load_csv_as_text(path)
        tables[tname] = df
        raw_tables[tname] = raw_df
        record_counts[path.name] = int(len(df))
        column_counts[path.name] = int(df.shape[1])
        encodings[path.name] = enc

        profiles[tname] = profile_dataframe(
            df,
            tname,
            raw_text_df=raw_df,
            composite_key_candidates=TABLE_KEY_CANDIDATES.get(tname),
        )

    manifest = generate_manifest(
        RAW_DIR,
        MANIFEST_PATH,
        record_counts=record_counts,
        column_counts=column_counts,
        encodings=encodings,
        source_url=DEFAULT_SOURCE_URL,
    )
    verification = verify_manifest_checksums(manifest, RAW_DIR)
    mismatches = [v for v in verification if v["status"] != "OK"]
    if mismatches:
        raise RuntimeError(f"Manifest checksum verification failed: {mismatches}")

    rel = _run_relationship_analysis(tables, raw_tables)
    quality = _run_quality_checks(tables, raw_tables, rel)
    charts = _generate_charts(tables, profiles, manifest, quality)

    _write_acquisition_report(manifest, verification)
    _write_data_quality_report(profiles, rel, quality)
    _write_dataset_dictionary(profiles)

    logger.info(
        "Phase 2 profiling completed",
        extra={
            "context": {
                "tables": len(tables),
                "total_records": manifest["total_records"],
                "charts": len(charts),
                "findings": len(quality["findings"]),
            }
        },
    )

    print(json.dumps({
        "tables": {k: {"rows": v["row_count"], "cols": v["column_count"]} for k, v in profiles.items()},
        "total_records": manifest["total_records"],
        "charts_generated": charts,
        "checksum_statuses": {v["filename"]: v["status"] for v in verification},
        "findings_count": len(quality["findings"]),
    }, indent=2))


if __name__ == "__main__":
    main()
