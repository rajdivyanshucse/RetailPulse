"""Automated tests for Phase 3 data cleaning, validation, audit, and immutability."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.cleaning.business_rules import (
    apply_geolocation_rules,
    apply_order_items_rules,
    apply_order_payments_rules,
    apply_order_reviews_rules,
    build_geolocation_zip_summary,
)
from src.cleaning.cleaning_pipeline import execute_cleaning_pipeline
from src.cleaning.date_cleaning import flag_order_chronology, parse_datetime_columns
from src.cleaning.duplicates import remove_exact_duplicates
from src.cleaning.identifier_cleaning import clean_zip_code_columns
from src.config.cleaning_config import TABLE_FILE_MAP
from src.ingestion.dataset_loader import compute_sha256
from src.validation.cleaning_audit import (
    write_cleaning_audit_json,
    write_cleaning_audit_report_md,
    write_cleaning_decisions_md,
)
from src.validation.relationship_checks import validate_relationships


def _build_synthetic_raw_dir(raw_dir: Path) -> None:
    """Create minimal valid 9-table CSV fixtures inside ``raw_dir`` for isolated testing."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    fixtures = {
        "product_category_name_translation.csv": (
            "product_category_name,product_category_name_english\n"
            "beleza_saude,health_beauty\n"
        ),
        "olist_customers_dataset.csv": (
            "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state\n"
            "c1,u1,01001,sao paulo,sp\n"
            "c2,u1,01001,Sao Paulo,SP\n"
        ),
        "olist_sellers_dataset.csv": (
            "seller_id,seller_zip_code_prefix,seller_city,seller_state\n"
            "s1,02002,CAMPINAS,sp\n"
        ),
        "olist_products_dataset.csv": (
            "product_id,product_category_name,product_name_lenght,product_description_lenght,product_photos_qty,product_weight_g,product_length_cm,product_height_cm,product_width_cm\n"
            "p1,beleza_saude,10,100,2,500,10,10,10\n"
            "p2,,10,100,1,0,10,10,10\n"
            "p3,pc_gamer,10,100,1,200,10,10,10\n"
        ),
        "olist_geolocation_dataset.csv": (
            "geolocation_zip_code_prefix,geolocation_lat,geolocation_lng,geolocation_city,geolocation_state\n"
            "01001,-23.55,-46.63,São Paulo,sp\n"
            "01001,-23.55,-46.63,São Paulo,sp\n"
            "01001,45.00,120.00,sao paulo,SP\n"
        ),
        "olist_orders_dataset.csv": (
            "order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date\n"
            "o1,c1,delivered,2018-01-10 10:00:00,2018-01-10 12:00:00,2018-01-10 11:00:00,2018-01-15 14:00:00,2018-01-20 00:00:00\n"
            "o2,c2,canceled,2018-02-01 09:00:00,,,,2018-02-15 00:00:00\n"
        ),
        "olist_order_items_dataset.csv": (
            "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value\n"
            "o1,1,p1,s1,2018-01-12 00:00:00,100.50,15.25\n"
            "o1,2,p2,s1,2018-01-12 00:00:00,50.00,0.00\n"
            "o2,1,p3,s1,2018-02-05 00:00:00,25.00,10.00\n"
        ),
        "olist_order_payments_dataset.csv": (
            "order_id,payment_sequential,payment_type,payment_installments,payment_value\n"
            "o1,1,credit_card,2,100.50\n"
            "o1,2,voucher,1,65.25\n"
            "o2,1,not_defined,0,0.00\n"
        ),
        "olist_order_reviews_dataset.csv": (
            "review_id,order_id,review_score,review_comment_title,review_comment_message,review_creation_date,review_answer_timestamp\n"
            "r1,o1,5,,,2018-01-16 00:00:00,2018-01-17 10:00:00\n"
            "r1,o2,1,Bad,Canceled order,2018-02-02 00:00:00,2018-02-03 10:00:00\n"
            "r2,o1,4,Good,,2018-01-18 00:00:00,2018-01-19 10:00:00\n"
        ),
    }
    for fname, content in fixtures.items():
        (raw_dir / fname).write_text(content, encoding="utf-8")


class TestPhase3CleaningUnits(unittest.TestCase):
    """Focused unit tests for individual cleaning modules."""

    def test_geolocation_exact_duplicate_removal_and_bounds_flag(self) -> None:
        df = pd.DataFrame(
            {
                "geolocation_zip_code_prefix": ["01001", "01001", "01001"],
                "geolocation_lat": [-23.55, -23.55, 45.0],
                "geolocation_lng": [-46.63, -46.63, 120.0],
                "geolocation_city": ["sao paulo", "sao paulo", "sao paulo"],
                "geolocation_state": ["SP", "SP", "SP"],
            }
        )
        dedup, metrics = remove_exact_duplicates(df, "geolocation")
        self.assertEqual(metrics["rows_removed"], 1)
        self.assertEqual(len(dedup), 2)

        flagged, geo_m = apply_geolocation_rules(dedup)
        self.assertEqual(geo_m["rows_outside_brazil_bounds"], 1)
        self.assertEqual(len(flagged), 2)  # Suspicious row preserved, not deleted.

        summary = build_geolocation_zip_summary(flagged)
        self.assertEqual(len(summary), 1)
        self.assertAlmostEqual(summary.loc[0, "median_lat"], -23.55)

    def test_leading_zero_zip_preservation(self) -> None:
        df = pd.DataFrame({"customer_zip_code_prefix": ["01001", "1001", "02345"]})
        cleaned, info = clean_zip_code_columns(df, ["customer_zip_code_prefix"])
        self.assertEqual(cleaned["customer_zip_code_prefix"].tolist(), ["01001", "01001", "02345"])
        self.assertEqual(info["customer_zip_code_prefix"]["padded_count"], 1)
        self.assertEqual(info["customer_zip_code_prefix"]["leading_zero_count"], 3)

    def test_date_parsing_and_chronology_flags_preserve_missing(self) -> None:
        df = pd.DataFrame(
            {
                "order_status": ["delivered", "canceled"],
                "order_purchase_timestamp": ["2018-01-10 10:00:00", "2018-02-01 09:00:00"],
                "order_approved_at": ["2018-01-10 12:00:00", None],
                "order_delivered_carrier_date": ["2018-01-10 11:00:00", None],
                "order_delivered_customer_date": ["2018-01-15 14:00:00", None],
                "order_estimated_delivery_date": ["2018-01-20 00:00:00", "2018-02-15 00:00:00"],
            }
        )
        parsed, _ = parse_datetime_columns(df, [c for c in df.columns if "timestamp" in c or "date" in c or "approved" in c])
        self.assertTrue(pd.isna(parsed.loc[1, "order_delivered_customer_date"]))
        flagged, metrics = flag_order_chronology(parsed)
        self.assertEqual(metrics["carrier_before_approved"], 1)
        self.assertTrue(bool(flagged.loc[0, "flag_has_chronology_issue"]))
        self.assertFalse(bool(flagged.loc[1, "flag_has_chronology_issue"]))

    def test_invalid_numeric_detection(self) -> None:
        items = pd.DataFrame({"price": [10.0, -5.0, 0.0], "freight_value": [0.0, -1.0, 5.0]})
        i_clean, i_m = apply_order_items_rules(items)
        self.assertEqual(i_m["price_le_zero"], 2)
        self.assertEqual(i_m["freight_negative"], 1)
        self.assertEqual(i_m["freight_zero"], 1)
        self.assertEqual(len(i_clean), 3)

        pays = pd.DataFrame(
            {"payment_value": [0.0, 50.0], "payment_installments": [0, 15], "payment_type": ["not_defined", "credit_card"]}
        )
        p_clean, p_m = apply_order_payments_rules(pays)
        self.assertEqual(p_m["payment_value_le_zero"], 1)
        self.assertEqual(p_m["payment_installments_zero"], 1)
        self.assertEqual(p_m["payment_type_not_defined"], 1)
        self.assertEqual(p_m["high_installments_gt_12"], 1)
        self.assertEqual(len(p_clean), 2)

        revs = pd.DataFrame(
            {"review_score": [5, 6], "review_comment_title": [None, "ok"], "review_comment_message": ["", "msg"]}
        )
        _, r_m = apply_order_reviews_rules(revs)
        self.assertEqual(r_m["invalid_review_score_count"], 1)
        self.assertEqual(r_m["has_comment_title_count"], 1)
        self.assertEqual(r_m["has_comment_message_count"], 1)


class TestPhase3PipelineIntegration(unittest.TestCase):
    """End-to-end pipeline test covering preservation, FKs, audit, immutability, and reruns."""

    def test_full_pipeline_rerun_and_immutability(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_dir = root / "raw"
            proc_dir = root / "processed"
            reports_dir = root / "reports"
            _build_synthetic_raw_dir(raw_dir)

            hashes_initial = {
                p.name: compute_sha256(p) for p in sorted(raw_dir.glob("*.csv"))
            }

            # Run 1
            clean_1, audit_1 = execute_cleaning_pipeline(raw_dir=raw_dir, processed_dir=proc_dir)
            self.assertEqual(audit_1["overall_status"], "PASS")
            self.assertTrue(audit_1["raw_immutability_verified"])

            # Verify expected cleaned outputs exist
            for _, (_, clean_name) in TABLE_FILE_MAP.items():
                self.assertTrue((proc_dir / clean_name).is_file(), f"Missing {clean_name}")

            # Verify preservation of repeated customers, multiple payments, multiple reviews
            self.assertEqual(len(clean_1["customers"]), 2)
            self.assertEqual(clean_1["customers"]["customer_unique_id"].nunique(), 1)
            self.assertEqual(len(clean_1["order_payments"]), 3)
            self.assertEqual(len(clean_1["order_reviews"]), 3)
            self.assertEqual(clean_1["order_reviews"]["review_id"].nunique(), 2)
            self.assertEqual(len(clean_1["geolocation"]), 2)  # 1 exact dup removed, 1 OOB kept

            # Verify CSV round-trip preserved leading-zero ZIP prefixes
            cust_csv = pd.read_csv(proc_dir / "customers_clean.csv", dtype=str)
            self.assertEqual(cust_csv.loc[0, "customer_zip_code_prefix"], "01001")

            # Verify FK checks pass
            rel = validate_relationships(clean_1)
            self.assertTrue(
                all(c["passed"] for c in rel["checks"]),
                f"Relationship check failed: {rel['checks']}",
            )

            # Audit report generation
            j_path = write_cleaning_audit_json(audit_1, reports_dir / "cleaning_audit.json")
            m_path = write_cleaning_audit_report_md(audit_1, reports_dir / "cleaning_audit_report.md")
            d_path = write_cleaning_decisions_md(audit_1, reports_dir / "cleaning_decisions.md")
            self.assertTrue(j_path.is_file() and m_path.is_file() and d_path.is_file())
            parsed_json = json.loads(j_path.read_text(encoding="utf-8"))
            self.assertEqual(parsed_json["tables"]["geolocation"]["rows_removed"], 1)

            # Run 2 (idempotent rerun)
            clean_2, audit_2 = execute_cleaning_pipeline(raw_dir=raw_dir, processed_dir=proc_dir)
            self.assertEqual(audit_2["overall_status"], "PASS")
            self.assertEqual(
                {k: len(v) for k, v in clean_1.items()},
                {k: len(v) for k, v in clean_2.items()},
            )

            # Raw immutability verified across reruns
            hashes_final = {
                p.name: compute_sha256(p) for p in sorted(raw_dir.glob("*.csv"))
            }
            self.assertEqual(hashes_initial, hashes_final)


if __name__ == "__main__":
    unittest.main()
