# Cleaning Decisions Log — RetailPulse AI

**Phase:** Phase 3 — Data Cleaning & Preprocessing  
Every decision below is grounded in verified Phase 2 profiling evidence.

---

## CD-01: Remove Exact Duplicate Rows in Geolocation Only

- **Problem:** Raw geolocation table contains massive exact row duplication.
- **Phase 2 Evidence:** Phase 2 found 261,831 exact duplicates (26.18% of 1,000,163 rows). Other 8 tables had 0 exact duplicates.
- **Decision:** Drop exact duplicates across all columns in geolocation_clean.csv (261,831 rows removed). Keep all rows in all other 8 tables.
- **Reason:** Identical (zip, lat, lng, city, state) duplicates add zero information and inflate storage/joins; legitimate repeated IDs in transactional tables represent distinct records.
- **Potential Analytical Impact:** Reduces geolocation size by 26.18% without losing distinct coordinate points; ZIP-level aggregation is still required before joining to customers/sellers.

## CD-02: Flag (Do Not Delete) Out-of-Bounds Geolocation Coordinates

- **Problem:** Some geolocation records fall outside Brazil's geographic borders.
- **Phase 2 Evidence:** Phase 2 detected 31 lat / 26 lng anomalies (27 distinct rows after deduplication outside approx Brazil bounds lat [-34, 6], lng [-75, -32]).
- **Decision:** Retain rows and add boolean flag `flag_outside_brazil_bounds`; provide reusable `build_geolocation_zip_summary()` helper using median of in-bounds coordinates.
- **Reason:** Deleting silently would hide data-entry anomalies and shrink raw-row reconciliation.
- **Potential Analytical Impact:** Map visualizations and ZIP centroids should filter `flag_outside_brazil_bounds == False` while full auditability remains intact.

## CD-03: Preserve Customer Identifiers and Repeated Buyers

- **Problem:** Olist assigns a new `customer_id` per order while `customer_unique_id` identifies the person.
- **Phase 2 Evidence:** Phase 2 found 99,441 unique `customer_id` vs 96,096 unique `customer_unique_id` (2,997 repeat customers).
- **Decision:** Preserve both columns as trimmed strings without merging records by name, city, or ZIP.
- **Reason:** Collapsing `customers` would break the 1:1 FK with `orders`; using `customer_id` alone breaks retention analytics.
- **Potential Analytical Impact:** Downstream cohort/RFM queries must aggregate by `customer_unique_id`.

## CD-04: Preserve Leading-Zero Brazilian Postal Codes (CEPs) as 5-Char Strings

- **Problem:** Standard CSV inference casts CEP prefixes to integers, stripping leading zeros.
- **Phase 2 Evidence:** Phase 2 found leading zeros in 24.13% of customers, 33.18% of sellers, and 24.57% of geolocation rows.
- **Decision:** Read and write all ZIP prefix columns as 5-character zero-padded strings (`dtype=str` validated via CSV round-trip).
- **Reason:** Prevents corrupting São Paulo and other southeastern Brazilian CEP prefixes.
- **Potential Analytical Impact:** Reliable joins between customers, sellers, and geolocation lookup tables.

## CD-05: Keep Monetary Columns Separate and Unrounded

- **Problem:** Payment value, item price, and freight are often mistakenly treated as interchangeable.
- **Phase 2 Evidence:** Phase 2 found 389 orders differing by > 0.01 BRL (net +2,870.39 BRL) between `payment_value` and `price + freight_value`.
- **Decision:** Preserve `price`, `freight_value`, and `payment_value` at full float64 precision; flag `price <= 0`, `freight < 0`, `freight == 0` (`383`), and `payment_value <= 0` (`9`) / `not_defined` (`3`).
- **Reason:** Zero freight can represent free shipping; zero payments can represent vouchers/adjustments; revenue definitions belong in KPI views (Phase 6), not destructive cleaning.
- **Potential Analytical Impact:** Ensures clean separation of product revenue, freight, and payment tenders.

## CD-06: Preserve Multiple Payments and Multiple Reviews per Order

- **Problem:** `review_id` is not unique and orders can have multiple line items, payments, or reviews.
- **Phase 2 Evidence:** Phase 2 found 2,961 multi-payment orders, 547 multi-review orders, and 814 repeated `review_id` rows; composite `(review_id, order_id)` IS unique.
- **Decision:** Preserve all records using composite keys `(order_id, order_item_id)`, `(order_id, payment_sequential)`, and `(review_id, order_id)`.
- **Reason:** Dropping repeated records loses legitimate split payments and multi-order/follow-up reviews.
- **Potential Analytical Impact:** Prevents data loss; downstream SQL must aggregate each table to `order_id` grain before combining.

## CD-07: Preserve Missing Timestamps and Flag Chronological Inversions

- **Problem:** Missing delivery dates and inverted milestone sequences exist in `orders`.
- **Phase 2 Evidence:** Phase 2 found 23 delivered orders missing at least one milestone timestamp and 1,382 orders with inverted timestamps (`carrier < approved`, `delivered < carrier`, `carrier < purchase`).
- **Decision:** Parse timestamps as naive local `datetime64` (`datetime64[us]` on pandas 3.x; no fabricated UTC conversion or imputation) and add boolean flags (`flag_has_chronology_issue`, `flag_delivered_missing_timestamp`, etc.).
- **Reason:** Fabricating dates corrupts SLA metrics; dropping non-delivered/canceled orders loses funnel visibility.
- **Potential Analytical Impact:** SLA duration queries must filter out null/flagged inversions explicitly and report exclusions.

## CD-08: Preserve Estimated Delivery Dates at Midnight Granularity

- **Problem:** `order_estimated_delivery_date` is stored at `00:00:00` across all rows.
- **Phase 2 Evidence:** Phase 2 found 99,441 midnight timestamps; raw timestamp vs calendar-date lateness differed by 1,292 orders.
- **Decision:** Do not modify `order_estimated_delivery_date`; document that SLA delay checks must compare calendar dates (`DATE`) vs timestamps deliberately.
- **Reason:** Altering promised dates changes original operational source truth.
- **Potential Analytical Impact:** Prevents 1,292 false-positive same-day late deliveries when calendar-date comparison is used.

## CD-09: Preserve Portuguese Categories, Untranslated Names, and Source Column Spelling

- **Problem:** 610 products have null category; 2 categories (13 products) lack English translations; source columns use `lenght` typo.
- **Phase 2 Evidence:** Phase 2 verified 610 null categories, 13 untranslated products (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`), and `product_name_lenght`/`product_description_lenght`.
- **Decision:** Keep original Portuguese labels, keep original column names, do not invent translations, and add `flag_category_missing` / `flag_category_untranslated`.
- **Reason:** Maintains 1:1 traceability back to raw source files; renaming/mapping belongs in staging/analytics views (Phase 5–6).
- **Potential Analytical Impact:** Zero silent loss of product rows; downstream category charts must left-join translations with explicit `'Unknown'` fallback.

## CD-10: Keep Optional Review Comments Null and Add Presence Flags

- **Problem:** Review titles and messages are frequently blank.
- **Phase 2 Evidence:** Phase 2 found 88.34% null titles and 58.70% null messages; `review_score` has 0 nulls.
- **Decision:** Preserve nulls and add `flag_has_comment_title` and `flag_has_comment_message`.
- **Reason:** Customers often submit star ratings without text; dropping them would severely bias review distributions.
- **Potential Analytical Impact:** Full rating dataset preserved; text-analysis workflows can filter directly on boolean flags.

## CD-11: Preserve City Diacritics While Adding Normalized ASCII Geolocation City

- **Problem:** Geolocation city names contain spelling/accent variants (8,011 raw vs 5,966 ASCII-folded).
- **Phase 2 Evidence:** Phase 2 detected 2,045 extra distinct variants due to casing, whitespace, and Portuguese diacritics.
- **Decision:** Trim/lowercase city names and uppercase 2-letter state codes; add `geolocation_city_normalized` (ASCII-folded) on geolocation without deleting original `geolocation_city`.
- **Reason:** Enables clean city-level grouping while retaining original Portuguese place names.
- **Potential Analytical Impact:** Prevents split aggregations across accented vs unaccented city variants.
