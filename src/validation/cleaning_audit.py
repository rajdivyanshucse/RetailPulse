"""Audit report writers for Phase 3 cleaning (JSON + Markdown)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.config.cleaning_config import (
    CLEANING_AUDIT_JSON,
    CLEANING_AUDIT_REPORT_MD,
    CLEANING_DECISIONS_MD,
    TIMEZONE_ASSUMPTION,
)


def write_cleaning_audit_json(
    audit_payload: dict[str, Any], output_path: Path = CLEANING_AUDIT_JSON
) -> Path:
    """Persist machine-readable cleaning audit payload to JSON."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(audit_payload, indent=2), encoding="utf-8")
    return out


def write_cleaning_audit_report_md(
    audit_payload: dict[str, Any], output_path: Path = CLEANING_AUDIT_REPORT_MD
) -> Path:
    """Write human-readable Markdown audit report covering every table and check."""
    lines = [
        "# Cleaning Audit Report — RetailPulse AI",
        "",
        "**Phase:** Phase 3 — Data Cleaning & Preprocessing  ",
        f"**Run Timestamp (UTC):** {audit_payload['generated_at_utc']}  ",
        f"**Overall Status:** **{audit_payload['overall_status']}**  ",
        f"**Raw Source Integrity (SHA-256 Unchanged):** **{audit_payload['raw_immutability_verified']}**  ",
        f"**Timezone Assumption:** {TIMEZONE_ASSUMPTION}  ",
        "",
        "---",
        "",
        "## 1. Before vs After Summary by Dataset",
        "",
        "| Dataset | Raw File | Clean File | Original Rows | Cleaned Rows | Rows Removed | Duplicates Before | Duplicates After | Orig Cols | Clean Cols |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for tname, info in audit_payload["tables"].items():
        dup = info["duplicates"]
        lines.append(
            f"| `{tname}` | `{info['raw_filename']}` | `{info['clean_filename']}` | "
            f"{info['rows_before']:,} | {info['rows_after']:,} | {info['rows_removed']:,} | "
            f"{dup['duplicates_before']:,} | {dup['duplicates_after']:,} | "
            f"{info['cols_before']} | {info['cols_after']} |"
        )

    lines.extend(["", "---", "", "## 2. Per-Dataset Audit Details", ""])
    for tname, info in audit_payload["tables"].items():
        lines.extend(
            [
                f"### `{tname}` (`{info['clean_filename']}`)",
                "",
                f"- **Rows:** {info['rows_before']:,} → {info['rows_after']:,} (removed: {info['rows_removed']:,})",
                f"- **Exclusion Reason:** {info['exclusion_reason']}",
                f"- **Transformations Performed:** {'; '.join(info['transformations'])}",
                f"- **Issues Intentionally Preserved:** {'; '.join(info['issues_preserved']) or 'None'}",
                "",
                "**Null Values Before & After (Columns with Nulls Only):**",
                "",
                "| Column | Nulls Before | Nulls After |",
                "| --- | ---: | ---: |",
            ]
        )
        null_cols = sorted(
            set(info["nulls_before"].keys()) | set(info["nulls_after"].keys())
        )
        had_null = False
        for col in null_cols:
            nb = info["nulls_before"].get(col, {}).get("null_count", 0)
            na = info["nulls_after"].get(col, {}).get("null_count", 0)
            if nb > 0 or na > 0:
                had_null = True
                lines.append(f"| `{col}` | {nb:,} | {na:,} |")
        if not had_null:
            lines.append("| *(none)* | 0 | 0 |")

        lines.extend(["", "**Datatype Changes (Raw Text Load → Cleaned Typed):**", "", "| Column | Before | After |", "| --- | --- | --- |"])
        for col, after_dt in info["dtypes_after"].items():
            before_dt = info["dtypes_before"].get(col, "(derived)")
            if before_dt != after_dt:
                lines.append(f"| `{col}` | `{before_dt}` | `{after_dt}` |")
        lines.append("")

    # Validation summary
    checks = audit_payload["validation_checks"]
    passed_cnt = sum(1 for c in checks if c["status"] == "PASS")
    warn_cnt = sum(1 for c in checks if c["status"] == "WARN")
    fail_cnt = sum(1 for c in checks if c["status"] == "FAIL")

    lines.extend(
        [
            "---",
            "",
            "## 3. Validation Checks Summary",
            "",
            f"- **PASS:** {passed_cnt}  |  **WARN (preserved source anomalies):** {warn_cnt}  |  **FAIL:** {fail_cnt}",
            "",
            "| Check | Status | Detail |",
            "| --- | --- | --- |",
        ]
    )
    for c in checks:
        lines.append(f"| `{c['check']}` | **{c['status']}** | {c['detail']} |")

    pres = audit_payload["relationship_preservation"]
    lines.extend(
        [
            "",
            "## 4. Multi-Record Relationship Preservation",
            "",
            f"- Unique `customer_id`: **{pres['customers_unique_customer_id']:,}** | Unique `customer_unique_id`: **{pres['customers_unique_customer_unique_id']:,}** (repeated customer rows preserved: **{pres['repeated_customer_unique_id_rows']:,}**)",
            f"- Orders with multiple items preserved: **{pres['orders_with_multiple_items']:,}**",
            f"- Orders with multiple payments preserved: **{pres['orders_with_multiple_payments']:,}**",
            f"- Orders with multiple reviews preserved: **{pres['orders_with_multiple_reviews']:,}**",
            "",
        ]
    )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def write_cleaning_decisions_md(
    audit_payload: dict[str, Any], output_path: Path = CLEANING_DECISIONS_MD
) -> Path:
    """Document rationale, Phase 2 evidence, and impact for every key cleaning decision."""
    geo_removed = audit_payload["tables"]["geolocation"]["rows_removed"]
    geo_out_bounds = audit_payload["tables"]["geolocation"]["rule_metrics"]["rows_outside_brazil_bounds"]
    orders_chrono = audit_payload["tables"]["orders"]["rule_metrics"]["orders_with_any_chronology_issue"]
    orders_deliv_miss = audit_payload["tables"]["orders"]["rule_metrics"]["delivered_missing_any_timestamp"]
    est_midnight = audit_payload["tables"]["orders"]["rule_metrics"]["estimated_delivery_at_midnight_count"]
    prod_miss = audit_payload["tables"]["products"]["rule_metrics"]["category_missing_count"]
    prod_untrans = audit_payload["tables"]["products"]["rule_metrics"]["category_untranslated_count"]
    pay_zero = audit_payload["tables"]["order_payments"]["rule_metrics"]["payment_value_le_zero"]
    pay_notdef = audit_payload["tables"]["order_payments"]["rule_metrics"]["payment_type_not_defined"]
    freight_zero = audit_payload["tables"]["order_items"]["rule_metrics"]["freight_zero"]
    rev_dups = audit_payload["tables"]["order_reviews"]["audit_repeated_keys"]["repeated_review_ids"]

    decisions = [
        {
            "id": "CD-01",
            "title": "Remove Exact Duplicate Rows in Geolocation Only",
            "problem": "Raw geolocation table contains massive exact row duplication.",
            "evidence": f"Phase 2 found 261,831 exact duplicates (26.18% of 1,000,163 rows). Other 8 tables had 0 exact duplicates.",
            "decision": f"Drop exact duplicates across all columns in geolocation_clean.csv ({geo_removed:,} rows removed). Keep all rows in all other 8 tables.",
            "reason": "Identical (zip, lat, lng, city, state) duplicates add zero information and inflate storage/joins; legitimate repeated IDs in transactional tables represent distinct records.",
            "impact": "Reduces geolocation size by 26.18% without losing distinct coordinate points; ZIP-level aggregation is still required before joining to customers/sellers.",
        },
        {
            "id": "CD-02",
            "title": "Flag (Do Not Delete) Out-of-Bounds Geolocation Coordinates",
            "problem": "Some geolocation records fall outside Brazil's geographic borders.",
            "evidence": f"Phase 2 detected 31 lat / 26 lng anomalies ({geo_out_bounds} distinct rows after deduplication outside approx Brazil bounds lat [-34, 6], lng [-75, -32]).",
            "decision": "Retain rows and add boolean flag `flag_outside_brazil_bounds`; provide reusable `build_geolocation_zip_summary()` helper using median of in-bounds coordinates.",
            "reason": "Deleting silently would hide data-entry anomalies and shrink raw-row reconciliation.",
            "impact": "Map visualizations and ZIP centroids should filter `flag_outside_brazil_bounds == False` while full auditability remains intact.",
        },
        {
            "id": "CD-03",
            "title": "Preserve Customer Identifiers and Repeated Buyers",
            "problem": "Olist assigns a new `customer_id` per order while `customer_unique_id` identifies the person.",
            "evidence": "Phase 2 found 99,441 unique `customer_id` vs 96,096 unique `customer_unique_id` (2,997 repeat customers).",
            "decision": "Preserve both columns as trimmed strings without merging records by name, city, or ZIP.",
            "reason": "Collapsing `customers` would break the 1:1 FK with `orders`; using `customer_id` alone breaks retention analytics.",
            "impact": "Downstream cohort/RFM queries must aggregate by `customer_unique_id`.",
        },
        {
            "id": "CD-04",
            "title": "Preserve Leading-Zero Brazilian Postal Codes (CEPs) as 5-Char Strings",
            "problem": "Standard CSV inference casts CEP prefixes to integers, stripping leading zeros.",
            "evidence": "Phase 2 found leading zeros in 24.13% of customers, 33.18% of sellers, and 24.57% of geolocation rows.",
            "decision": "Read and write all ZIP prefix columns as 5-character zero-padded strings (`dtype=str` validated via CSV round-trip).",
            "reason": "Prevents corrupting São Paulo and other southeastern Brazilian CEP prefixes.",
            "impact": "Reliable joins between customers, sellers, and geolocation lookup tables.",
        },
        {
            "id": "CD-05",
            "title": "Keep Monetary Columns Separate and Unrounded",
            "problem": "Payment value, item price, and freight are often mistakenly treated as interchangeable.",
            "evidence": "Phase 2 found 389 orders differing by > 0.01 BRL (net +2,870.39 BRL) between `payment_value` and `price + freight_value`.",
            "decision": "Preserve `price`, `freight_value`, and `payment_value` at full float64 precision; flag `price <= 0`, `freight < 0`, `freight == 0` (`" + str(freight_zero) + "`), and `payment_value <= 0` (`" + str(pay_zero) + "`) / `not_defined` (`" + str(pay_notdef) + "`).",
            "reason": "Zero freight can represent free shipping; zero payments can represent vouchers/adjustments; revenue definitions belong in KPI views (Phase 6), not destructive cleaning.",
            "impact": "Ensures clean separation of product revenue, freight, and payment tenders.",
        },
        {
            "id": "CD-06",
            "title": "Preserve Multiple Payments and Multiple Reviews per Order",
            "problem": "`review_id` is not unique and orders can have multiple line items, payments, or reviews.",
            "evidence": f"Phase 2 found 2,961 multi-payment orders, 547 multi-review orders, and {rev_dups} repeated `review_id` rows; composite `(review_id, order_id)` IS unique.",
            "decision": "Preserve all records using composite keys `(order_id, order_item_id)`, `(order_id, payment_sequential)`, and `(review_id, order_id)`.",
            "reason": "Dropping repeated records loses legitimate split payments and multi-order/follow-up reviews.",
            "impact": "Prevents data loss; downstream SQL must aggregate each table to `order_id` grain before combining.",
        },
        {
            "id": "CD-07",
            "title": "Preserve Missing Timestamps and Flag Chronological Inversions",
            "problem": "Missing delivery dates and inverted milestone sequences exist in `orders`.",
            "evidence": f"Phase 2 found {orders_deliv_miss} delivered orders missing at least one milestone timestamp and {orders_chrono:,} orders with inverted timestamps (`carrier < approved`, `delivered < carrier`, `carrier < purchase`).",
            "decision": "Parse timestamps as naive local `datetime64` (`datetime64[us]` on pandas 3.x; no fabricated UTC conversion or imputation) and add boolean flags (`flag_has_chronology_issue`, `flag_delivered_missing_timestamp`, etc.).",
            "reason": "Fabricating dates corrupts SLA metrics; dropping non-delivered/canceled orders loses funnel visibility.",
            "impact": "SLA duration queries must filter out null/flagged inversions explicitly and report exclusions.",
        },
        {
            "id": "CD-08",
            "title": "Preserve Estimated Delivery Dates at Midnight Granularity",
            "problem": "`order_estimated_delivery_date` is stored at `00:00:00` across all rows.",
            "evidence": f"Phase 2 found {est_midnight:,} midnight timestamps; raw timestamp vs calendar-date lateness differed by 1,292 orders.",
            "decision": "Do not modify `order_estimated_delivery_date`; document that SLA delay checks must compare calendar dates (`DATE`) vs timestamps deliberately.",
            "reason": "Altering promised dates changes original operational source truth.",
            "impact": "Prevents 1,292 false-positive same-day late deliveries when calendar-date comparison is used.",
        },
        {
            "id": "CD-09",
            "title": "Preserve Portuguese Categories, Untranslated Names, and Source Column Spelling",
            "problem": "610 products have null category; 2 categories (13 products) lack English translations; source columns use `lenght` typo.",
            "evidence": f"Phase 2 verified {prod_miss} null categories, {prod_untrans} untranslated products (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`), and `product_name_lenght`/`product_description_lenght`.",
            "decision": "Keep original Portuguese labels, keep original column names, do not invent translations, and add `flag_category_missing` / `flag_category_untranslated`.",
            "reason": "Maintains 1:1 traceability back to raw source files; renaming/mapping belongs in staging/analytics views (Phase 5–6).",
            "impact": "Zero silent loss of product rows; downstream category charts must left-join translations with explicit `'Unknown'` fallback.",
        },
        {
            "id": "CD-10",
            "title": "Keep Optional Review Comments Null and Add Presence Flags",
            "problem": "Review titles and messages are frequently blank.",
            "evidence": "Phase 2 found 88.34% null titles and 58.70% null messages; `review_score` has 0 nulls.",
            "decision": "Preserve nulls and add `flag_has_comment_title` and `flag_has_comment_message`.",
            "reason": "Customers often submit star ratings without text; dropping them would severely bias review distributions.",
            "impact": "Full rating dataset preserved; text-analysis workflows can filter directly on boolean flags.",
        },
        {
            "id": "CD-11",
            "title": "Preserve City Diacritics While Adding Normalized ASCII Geolocation City",
            "problem": "Geolocation city names contain spelling/accent variants (8,011 raw vs 5,966 ASCII-folded).",
            "evidence": "Phase 2 detected 2,045 extra distinct variants due to casing, whitespace, and Portuguese diacritics.",
            "decision": "Trim/lowercase city names and uppercase 2-letter state codes; add `geolocation_city_normalized` (ASCII-folded) on geolocation without deleting original `geolocation_city`.",
            "reason": "Enables clean city-level grouping while retaining original Portuguese place names.",
            "impact": "Prevents split aggregations across accented vs unaccented city variants.",
        },
    ]

    lines = [
        "# Cleaning Decisions Log — RetailPulse AI",
        "",
        "**Phase:** Phase 3 — Data Cleaning & Preprocessing  ",
        "Every decision below is grounded in verified Phase 2 profiling evidence.",
        "",
        "---",
        "",
    ]
    for d in decisions:
        lines.extend(
            [
                f"## {d['id']}: {d['title']}",
                "",
                f"- **Problem:** {d['problem']}",
                f"- **Phase 2 Evidence:** {d['evidence']}",
                f"- **Decision:** {d['decision']}",
                f"- **Reason:** {d['reason']}",
                f"- **Potential Analytical Impact:** {d['impact']}",
                "",
            ]
        )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    return out
