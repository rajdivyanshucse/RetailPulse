"""Automated tests for Phase 2 dataset loader, manifest, and data profiler."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.ingestion.dataset_loader import (
    compute_sha256,
    discover_csv_files,
    generate_manifest,
    load_csv_as_text,
    load_csv_safely,
    verify_manifest_checksums,
)
from src.validation.data_profiler import (
    calculate_missing_values,
    check_foreign_key_integrity,
    check_key_uniqueness,
    detect_duplicates,
    detect_leading_zeros,
    profile_dataframe,
)


class TestDatasetLoaderAndManifest(unittest.TestCase):
    """Test CSV discovery, safe loading, manifest creation, and SHA-256 verification."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

        self.orders_csv = self.tmp_dir / "orders.csv"
        self.orders_csv.write_text(
            "order_id,customer_id,zip_prefix,amount\n"
            "o1,c1,01001,100.50\n"
            "o2,c2,02002,200.00\n"
            "o3,c3,01001,\n",
            encoding="utf-8",
        )

        self.latin_csv = self.tmp_dir / "latin.csv"
        self.latin_csv.write_bytes(
            "city,state\nSão Paulo,SP\n".encode("latin-1")
        )

        (self.tmp_dir / "ignore.txt").write_text("not a csv", encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_discover_csv_files(self) -> None:
        files = discover_csv_files(self.tmp_dir)
        self.assertEqual([p.name for p in files], ["latin.csv", "orders.csv"])

    def test_discover_missing_dir_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            discover_csv_files(self.tmp_dir / "missing_dir")

    def test_load_csv_safely_and_encoding_fallback(self) -> None:
        df, enc = load_csv_safely(self.orders_csv)
        self.assertEqual(enc, "utf-8")
        self.assertEqual(df.shape, (3, 4))

        df_latin, enc_latin = load_csv_safely(self.latin_csv)
        self.assertEqual(enc_latin, "latin-1")
        self.assertEqual(df_latin.loc[0, "city"], "São Paulo")

    def test_load_csv_as_text_preserves_leading_zeros(self) -> None:
        df_text, _ = load_csv_as_text(self.orders_csv)
        self.assertEqual(df_text.loc[0, "zip_prefix"], "01001")
        self.assertEqual(df_text.loc[2, "amount"], "")

    def test_manifest_generation_and_sha256_verification(self) -> None:
        manifest_path = self.tmp_dir / "manifest.json"
        manifest = generate_manifest(
            self.tmp_dir,
            manifest_path,
            record_counts={"orders.csv": 3, "latin.csv": 1},
            column_counts={"orders.csv": 4, "latin.csv": 2},
            encodings={"orders.csv": "utf-8", "latin.csv": "latin-1"},
        )
        self.assertTrue(manifest_path.is_file())
        loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(loaded["file_count"], 2)
        self.assertEqual(loaded["total_records"], 4)

        expected_sha = hashlib.sha256(self.orders_csv.read_bytes()).hexdigest()
        self.assertEqual(compute_sha256(self.orders_csv), expected_sha)

        checks = verify_manifest_checksums(manifest, self.tmp_dir)
        self.assertTrue(all(c["status"] == "OK" for c in checks))

        # Tamper with a file to confirm mismatch detection
        self.orders_csv.write_text("corrupted\n", encoding="utf-8")
        checks_after = verify_manifest_checksums(manifest, self.tmp_dir)
        statuses = {c["filename"]: c["status"] for c in checks_after}
        self.assertEqual(statuses["orders.csv"], "MISMATCH")
        self.assertEqual(statuses["latin.csv"], "OK")


class TestDataProfiler(unittest.TestCase):
    """Test missing-value, duplicate, key uniqueness, FK integrity, and leading-zero checks."""

    def test_missing_values_calculation(self) -> None:
        df = pd.DataFrame({"a": [1.0, None, 3.0, None], "b": ["x", "y", "z", "w"]})
        res = calculate_missing_values(df)
        self.assertEqual(res["a"]["null_count"], 2)
        self.assertEqual(res["a"]["null_pct"], 50.0)
        self.assertEqual(res["b"]["null_count"], 0)
        self.assertEqual(res["b"]["non_null_count"], 4)

    def test_duplicate_detection(self) -> None:
        df = pd.DataFrame({"id": ["1", "2", "1"], "val": [10, 20, 10]})
        all_dups = detect_duplicates(df)
        self.assertEqual(all_dups["duplicate_rows"], 1)
        sub_dups = detect_duplicates(df, subset=["id"])
        self.assertEqual(sub_dups["duplicate_rows"], 1)

    def test_key_uniqueness(self) -> None:
        df = pd.DataFrame(
            {
                "order_id": ["o1", "o1", "o2"],
                "item_id": [1, 2, 1],
                "nullable_id": ["x", None, "z"],
            }
        )
        self.assertFalse(check_key_uniqueness(df, ["order_id"])["is_unique"])
        self.assertTrue(check_key_uniqueness(df, ["order_id", "item_id"])["is_unique"])
        null_res = check_key_uniqueness(df, ["nullable_id"])
        self.assertFalse(null_res["is_unique"])
        self.assertEqual(null_res["null_key_rows"], 1)

    def test_foreign_key_integrity_and_cardinality(self) -> None:
        parents = pd.DataFrame({"order_id": ["o1", "o2", "o3"]})
        children = pd.DataFrame({"order_id": ["o1", "o1", "o2", "o999"]})
        res = check_foreign_key_integrity(
            children, "order_id", parents, "order_id",
            child_name="items", parent_name="orders"
        )
        self.assertEqual(res["orphan_distinct_keys"], 1)
        self.assertEqual(res["orphan_child_rows"], 1)
        self.assertEqual(res["parent_keys_without_child"], 1)
        self.assertEqual(res["match_rate_pct"], 75.0)
        self.assertTrue(res["parent_is_unique"])
        self.assertFalse(res["child_is_unique"])
        self.assertIn("1:N", res["cardinality"])

    def test_leading_zero_detection(self) -> None:
        s = pd.Series(["01001", "02345", "13020", ""])
        res = detect_leading_zeros(s, "customer_zip_code_prefix")
        self.assertIsNotNone(res)
        self.assertEqual(res["leading_zero_count"], 2)
        self.assertEqual(res["digit_length_distribution"], {"5": 3})

    def test_profile_dataframe_excludes_ids_from_numerical_stats(self) -> None:
        df = pd.DataFrame(
            {
                "order_id": ["o1", "o2", "o3", "o4"],
                "zip_code_prefix": [1001, 2002, 3003, 4004],
                "price": [10.0, 20.0, 30.0, 1000.0],
                "order_purchase_timestamp": [
                    "2018-01-01 10:00:00",
                    "2018-01-02 10:00:00",
                    "2018-01-03 10:00:00",
                    None,
                ],
                "status": ["delivered", "delivered", "shipped", "delivered"],
            }
        )
        raw_df = pd.DataFrame(
            {
                "order_id": ["o1", "o2", "o3", "o4"],
                "zip_code_prefix": ["01001", "02002", "03003", "04004"],
                "price": ["10.0", "20.0", "30.0", "1000.0"],
                "order_purchase_timestamp": [
                    "2018-01-01 10:00:00",
                    "2018-01-02 10:00:00",
                    "2018-01-03 10:00:00",
                    "",
                ],
                "status": ["delivered", "delivered", "shipped", "delivered"],
            }
        )
        profile = profile_dataframe(df, "orders", raw_text_df=raw_df)
        self.assertIn("price", profile["numerical_stats"])
        self.assertNotIn("zip_code_prefix", profile["numerical_stats"])
        self.assertIn("order_id", profile["candidate_primary_keys"]["single_column_candidates"])
        self.assertIn("order_purchase_timestamp", profile["date_stats"])
        self.assertTrue(len(profile["leading_zero_findings"]) >= 1)


if __name__ == "__main__":
    unittest.main()
