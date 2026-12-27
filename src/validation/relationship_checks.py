"""Referential integrity and cardinality validation across cleaned tables."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.config.cleaning_config import FOREIGN_KEY_RULES
from src.validation.data_profiler import check_foreign_key_integrity


def validate_relationships(clean_tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Validate all core FK constraints, multi-record preservation, and translation coverage."""
    fk_results: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []

    for rule in FOREIGN_KEY_RULES:
        child_name = rule["child"]
        parent_name = rule["parent"]
        res = check_foreign_key_integrity(
            clean_tables[child_name],
            rule["child_col"],
            clean_tables[parent_name],
            rule["parent_col"],
            child_name=child_name,
            parent_name=parent_name,
        )
        fk_results.append(res)
        passed = res["orphan_distinct_keys"] == 0 and res["orphan_child_rows"] == 0
        checks.append(
            {
                "check": f"fk.{res['relationship']}",
                "status": "PASS" if passed else "FAIL",
                "passed": passed,
                "severity": "error",
                "detail": (
                    f"match_rate={res['match_rate_pct']:.2f}%, "
                    f"orphans={res['orphan_distinct_keys']}, "
                    f"cardinality={res['cardinality']}"
                ),
            }
        )

    # Confirm 1:N relationships were preserved (not collapsed or deduplicated away).
    customers = clean_tables["customers"]
    orders = clean_tables["orders"]
    items = clean_tables["order_items"]
    payments = clean_tables["order_payments"]
    reviews = clean_tables["order_reviews"]
    products = clean_tables["products"]
    trans = clean_tables["product_category_translation"]

    preservation = {
        "customers_unique_customer_id": int(customers["customer_id"].nunique()),
        "customers_unique_customer_unique_id": int(customers["customer_unique_id"].nunique()),
        "repeated_customer_unique_id_rows": int(
            customers.duplicated(subset=["customer_unique_id"], keep="first").sum()
        ),
        "orders_with_multiple_items": int((items.groupby("order_id").size() > 1).sum()),
        "orders_with_multiple_payments": int((payments.groupby("order_id").size() > 1).sum()),
        "orders_with_multiple_reviews": int((reviews.groupby("order_id").size() > 1).sum()),
        "orders_total": int(len(orders)),
    }

    trans_fk = check_foreign_key_integrity(
        products,
        "product_category_name",
        trans,
        "product_category_name",
        child_name="products",
        parent_name="product_category_translation",
    )
    fk_results.append(trans_fk)
    checks.append(
        {
            "check": "fk.products.product_category_name -> product_category_translation",
            "status": "WARN" if trans_fk["orphan_distinct_keys"] > 0 else "PASS",
            "passed": True,
            "severity": "warning",
            "detail": (
                f"untranslated_categories={trans_fk['orphan_distinct_keys']} "
                f"({trans_fk['orphan_child_rows']} product rows; preserved without inventing translations)"
            ),
        }
    )

    return {
        "fk_results": fk_results,
        "checks": checks,
        "relationship_preservation": preservation,
    }
