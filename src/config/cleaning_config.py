"""Declarative configuration for Phase 3 data cleaning and preprocessing."""

from __future__ import annotations

from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
REPORTS_DIR = REPO_ROOT / "reports"
MANIFEST_PATH = REPORTS_DIR / "dataset_manifest.json"

CLEANING_AUDIT_JSON = REPORTS_DIR / "cleaning_audit.json"
CLEANING_AUDIT_REPORT_MD = REPORTS_DIR / "cleaning_audit_report.md"
CLEANING_DECISIONS_MD = REPORTS_DIR / "cleaning_decisions.md"

# Raw source filename -> cleaned output filename in data/processed/
TABLE_FILE_MAP: dict[str, tuple[str, str]] = {
    "product_category_translation": (
        "product_category_name_translation.csv",
        "product_category_translation_clean.csv",
    ),
    "customers": ("olist_customers_dataset.csv", "customers_clean.csv"),
    "sellers": ("olist_sellers_dataset.csv", "sellers_clean.csv"),
    "products": ("olist_products_dataset.csv", "products_clean.csv"),
    "geolocation": ("olist_geolocation_dataset.csv", "geolocation_clean.csv"),
    "orders": ("olist_orders_dataset.csv", "orders_clean.csv"),
    "order_items": ("olist_order_items_dataset.csv", "order_items_clean.csv"),
    "order_payments": ("olist_order_payments_dataset.csv", "order_payments_clean.csv"),
    "order_reviews": ("olist_order_reviews_dataset.csv", "order_reviews_clean.csv"),
}

# Controlled execution order: reference/dimension tables before transactional tables.
PIPELINE_ORDER: tuple[str, ...] = (
    "product_category_translation",
    "customers",
    "sellers",
    "products",
    "geolocation",
    "orders",
    "order_items",
    "order_payments",
    "order_reviews",
)

# String identifiers preserved strictly as strings (never cast to numeric).
STRING_ID_COLUMNS: dict[str, tuple[str, ...]] = {
    "customers": ("customer_id", "customer_unique_id"),
    "sellers": ("seller_id",),
    "products": ("product_id",),
    "geolocation": (),
    "orders": ("order_id", "customer_id"),
    "order_items": ("order_id", "order_item_id", "product_id", "seller_id"),
    "order_payments": ("order_id",),
    "order_reviews": ("review_id", "order_id"),
    "product_category_translation": (),
}

# Brazilian 5-digit CEP prefixes preserved with leading zeros.
ZIP_CODE_COLUMNS: dict[str, tuple[str, ...]] = {
    "customers": ("customer_zip_code_prefix",),
    "sellers": ("seller_zip_code_prefix",),
    "geolocation": ("geolocation_zip_code_prefix",),
}
ZIP_EXPECTED_LENGTH = 5

# Timestamp / datetime columns standardized to pandas datetime64[ns] (naive wall-clock).
DATE_COLUMNS: dict[str, tuple[str, ...]] = {
    "orders": (
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ),
    "order_items": ("shipping_limit_date",),
    "order_reviews": ("review_creation_date", "review_answer_timestamp"),
}

TIMEZONE_ASSUMPTION = (
    "Naive local timestamps preserved as provided by Olist (no timezone offset in source CSV; "
    "no UTC conversion or guessing applied). Date-only vs timestamp-level comparisons are "
    "kept distinct because order_estimated_delivery_date is stored at 00:00:00."
)

# Floating-point measures preserving original monetary/coordinate precision.
FLOAT_COLUMNS: dict[str, tuple[str, ...]] = {
    "geolocation": ("geolocation_lat", "geolocation_lng"),
    "order_items": ("price", "freight_value"),
    "order_payments": ("payment_value",),
}

# Nullable integer columns (pandas Int64 preserves integer type alongside nulls).
NULLABLE_INT_COLUMNS: dict[str, tuple[str, ...]] = {
    "order_payments": ("payment_sequential", "payment_installments"),
    "order_reviews": ("review_score",),
    "products": (
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ),
}

# Categorical/text normalization columns.
CITY_COLUMNS: dict[str, tuple[str, ...]] = {
    "customers": ("customer_city",),
    "sellers": ("seller_city",),
    "geolocation": ("geolocation_city",),
}

STATE_COLUMNS: dict[str, tuple[str, ...]] = {
    "customers": ("customer_state",),
    "sellers": ("seller_state",),
    "geolocation": ("geolocation_state",),
}

CATEGORICAL_COLUMNS: dict[str, tuple[str, ...]] = {
    "customers": ("customer_state",),
    "sellers": ("seller_state",),
    "geolocation": ("geolocation_state",),
    "orders": ("order_status",),
    "order_payments": ("payment_type",),
    "products": ("product_category_name",),
    "product_category_translation": (
        "product_category_name",
        "product_category_name_english",
    ),
}

# Expected unique primary keys (single or composite) on cleaned tables.
EXPECTED_PRIMARY_KEYS: dict[str, tuple[str, ...] | None] = {
    "customers": ("customer_id",),
    "sellers": ("seller_id",),
    "products": ("product_id",),
    "geolocation": None,  # Multiple coordinates per zip prefix are expected.
    "orders": ("order_id",),
    "order_items": ("order_id", "order_item_id"),
    "order_payments": ("order_id", "payment_sequential"),
    "order_reviews": ("review_id", "order_id"),  # review_id alone is NOT unique.
    "product_category_translation": ("product_category_name",),
}

# Tables where exact duplicate rows across ALL columns may be safely dropped.
TABLES_REMOVE_EXACT_DUPLICATES: frozenset[str] = frozenset({"geolocation"})

# Approximate Brazil geographic bounding box (flag only — do NOT silently drop).
BRAZIL_LAT_MIN = -34.0
BRAZIL_LAT_MAX = 6.0
BRAZIL_LNG_MIN = -75.0
BRAZIL_LNG_MAX = -32.0

VALID_REVIEW_SCORES: tuple[int, ...] = (1, 2, 3, 4, 5)
EXPECTED_ORDER_STATUSES: tuple[str, ...] = (
    "approved",
    "canceled",
    "created",
    "delivered",
    "invoiced",
    "processing",
    "shipped",
    "unavailable",
)
EXPECTED_PAYMENT_TYPES: tuple[str, ...] = (
    "boleto",
    "credit_card",
    "debit_card",
    "not_defined",
    "voucher",
)
HIGH_INSTALLMENT_THRESHOLD = 12

# Declarative per-column missing-value handling policies (no blanket fillna).
MISSING_VALUE_POLICIES: dict[str, dict[str, dict[str, Any]]] = {
    "orders": {
        "order_approved_at": {
            "classification": "Operational / status-dependent (mostly canceled/created, 14 delivered)",
            "expected": "Partially expected",
            "strategy": "preserve_null",
            "rationale": "Do not fabricate approval timestamps.",
        },
        "order_delivered_carrier_date": {
            "classification": "Operational / status-dependent (2 delivered)",
            "expected": "Partially expected",
            "strategy": "preserve_null",
            "rationale": "Do not fabricate carrier handoff timestamps.",
        },
        "order_delivered_customer_date": {
            "classification": "Operational / status-dependent (8 delivered)",
            "expected": "Partially expected",
            "strategy": "preserve_null",
            "rationale": "Do not fabricate customer delivery dates; SLA metrics filter explicitly.",
        },
    },
    "products": {
        "product_category_name": {
            "classification": "Catalog metadata gap (610 products)",
            "expected": "Problematic for category rollups",
            "strategy": "preserve_null_and_flag",
            "rationale": "Preserve raw Portuguese values; add flag_category_missing without inventing categories.",
        },
        "product_name_lenght": {
            "classification": "Catalog metadata gap (co-occurs with missing category)",
            "expected": "Problematic",
            "strategy": "preserve_null",
            "rationale": "Do not impute text lengths; source column spelling preserved.",
        },
        "product_description_lenght": {
            "classification": "Catalog metadata gap (co-occurs with missing category)",
            "expected": "Problematic",
            "strategy": "preserve_null",
            "rationale": "Do not impute text lengths; source column spelling preserved.",
        },
        "product_photos_qty": {
            "classification": "Catalog metadata gap (co-occurs with missing category)",
            "expected": "Problematic",
            "strategy": "preserve_null",
            "rationale": "Do not assume zero photos when metadata block is absent.",
        },
        "product_weight_g": {
            "classification": "Minor catalog metadata gap (2 products)",
            "expected": "Problematic",
            "strategy": "preserve_null",
            "rationale": "Preserve nulls rather than guessing physical weight.",
        },
        "product_length_cm": {
            "classification": "Minor catalog metadata gap (2 products)",
            "expected": "Problematic",
            "strategy": "preserve_null",
            "rationale": "Preserve nulls rather than guessing physical dimensions.",
        },
        "product_height_cm": {
            "classification": "Minor catalog metadata gap (2 products)",
            "expected": "Problematic",
            "strategy": "preserve_null",
            "rationale": "Preserve nulls rather than guessing physical dimensions.",
        },
        "product_width_cm": {
            "classification": "Minor catalog metadata gap (2 products)",
            "expected": "Problematic",
            "strategy": "preserve_null",
            "rationale": "Preserve nulls rather than guessing physical dimensions.",
        },
    },
    "order_reviews": {
        "review_comment_title": {
            "classification": "Optional free-text user input (88.34% null)",
            "expected": "Expected",
            "strategy": "preserve_null_and_flag",
            "rationale": "Reviews remain valid without comments; add flag_has_comment_title.",
        },
        "review_comment_message": {
            "classification": "Optional free-text user input (58.70% null)",
            "expected": "Expected",
            "strategy": "preserve_null_and_flag",
            "rationale": "Reviews remain valid without comments; add flag_has_comment_message.",
        },
    },
}

# Core foreign-key checks enforced during Phase 3 validation.
FOREIGN_KEY_RULES: tuple[dict[str, str], ...] = (
    {
        "child": "orders",
        "child_col": "customer_id",
        "parent": "customers",
        "parent_col": "customer_id",
    },
    {
        "child": "order_items",
        "child_col": "order_id",
        "parent": "orders",
        "parent_col": "order_id",
    },
    {
        "child": "order_items",
        "child_col": "product_id",
        "parent": "products",
        "parent_col": "product_id",
    },
    {
        "child": "order_items",
        "child_col": "seller_id",
        "parent": "sellers",
        "parent_col": "seller_id",
    },
    {
        "child": "order_payments",
        "child_col": "order_id",
        "parent": "orders",
        "parent_col": "order_id",
    },
    {
        "child": "order_reviews",
        "child_col": "order_id",
        "parent": "orders",
        "parent_col": "order_id",
    },
)
