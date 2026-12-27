# Data Quality Report — RetailPulse AI

**Phase:** Phase 2 — Data Acquisition & Initial Profiling  
**Mode:** Detection & Reporting Only (**no rows deleted, imputed, or modified**)  

---

## 1. Executive Summary

- **Tables Profiled:** 9
- **Issues Identified:** 18 (**Critical:** 2, **High:** 6, **Medium:** 6, **Low:** 4)
- **Overall Readiness:** Real data is structurally usable and rich, but requires careful relational grain design, geolocation deduplication, timestamp/status filtering rules, and explicit financial reconciliation before analytics in Phases 3–6.

---

## 2. Severity-Classified Findings

| Severity | Area | Table(s) | Finding | Analytical Impact |
| --- | --- | --- | --- | --- |
| **Critical** | Join Fan-Out / Multi-Table Grain | `order_items, order_payments, order_reviews` | Naive raw join at order_id grain expands 99,441 orders into 119,143 rows (1.1981x multiplier; max 63 rows for one order). | Would silently inflate revenue, freight, payment, and review counts if unaggregated. |
| **Critical** | Customer Identifier Semantics | `olist_customers_dataset` | 99,441 unique customer_id values vs 96,096 unique customer_unique_id values (2,997 repeat buyers). | Using customer_id instead of customer_unique_id produces 0% repeat rate and invalid cohorts. |
| **High** | Geolocation Duplicates & Coordinate Outliers | `olist_geolocation_dataset` | Exact duplicate rows: 261,831 (26.18%). Zip prefix is non-unique (avg 52.6 rows/zip, max 1146). Coordinates outside approx Brazil box: 31 lat, 26 lng. | Causes severe fan-out on raw zip joins and distorts map visualizations unless aggregated/cleaned. |
| **High** | Missing Delivery Timestamps on Delivered Orders | `olist_orders_dataset` | Among orders with status='delivered': 8 missing delivered_customer_date, 2 missing delivered_carrier_date, 14 missing approved_at. | Affects delivery duration and SLA delay rate denominators if unhandled. |
| **High** | Invalid Chronological Timestamp Sequences | `olist_orders_dataset` | carrier < approved: 1359; delivered_customer < carrier: 23; carrier < purchase: 166; approved < purchase: 0; delivered < purchase: 0. | Produces negative handling or transit durations in SLA metrics. |
| **High** | Orders Missing Line Items | `olist_orders_dataset / olist_order_items_dataset` | 775 orders have zero order_items records (status breakdown: {'unavailable': 603, 'canceled': 164, 'created': 5, 'invoiced': 2, 'shipped': 1}). | Creates divergence between order counts on orders table vs item-based revenue counts. |
| **High** | Payment vs Item+Freight Reconciliation Discrepancies | `order_items vs order_payments` | Across 98,665 orders in both tables, 389 differ by > 0.01 BRL and 249 differ by > 1.00 BRL (net payment minus items+freight: 2,870.39 BRL). | Confirms payment_value and item price+freight are not interchangeable. |
| **High** | Review Key Non-Uniqueness | `olist_order_reviews_dataset` | review_id has 789 duplicated IDs (1603 rows). 547 orders have multiple reviews. Composite (review_id, order_id) unique: True. | Must define order-level vs review-level grain explicitly; review_id alone cannot be PK. |
| **Medium** | Leading Zeros in Postal Codes | `customers, sellers, geolocation` | Leading-zero CEP prefixes: customers=23,995 (24.13%), sellers=1,027 (33.18%), geolocation=245,733 (24.57%). Length != 5: 0 across all three tables. | Reading as integers strips leading zeros (e.g., São Paulo CEPs) and breaks zip joins. |
| **Medium** | Missing Product Categories & Translations | `olist_products_dataset / translation` | 610 products have null category; 13 products have category names missing from translation table (['pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos']). Together affecting 1,627 order_items rows. | Inner-joining translations drops revenue; left-join with explicit 'Unknown' fallback required. |
| **Medium** | Suspicious Zero/Special Payment & Freight Values | `order_payments, order_items, products` | payment_value == 0: 9; payment_installments == 0: 2; payment_type == 'not_defined': 3; freight_value == 0: 383; product_weight_g == 0: 4. | Requires explicit business rules (vouchers, free shipping, undefined payments) in Phase 3. |
| **Medium** | Estimated Delivery Timestamp Midnight Granularity | `olist_orders_dataset` | 99,441 estimated dates are stored at 00:00:00. Raw timestamp delay count (7,826) vs calendar-date delay count (6,534) differs by 1,292 orders. | Comparing raw timestamps inflates delay rate on same-day deliveries. |
| **Medium** | City Name Spelling & Diacritic Variants | `olist_geolocation_dataset` | Raw distinct geolocation_city values: 8,011 vs ASCII-lowercased distinct values: 5,966. | Accented/unaccented variants split city-level aggregations unless normalized. |
| **Medium** | Partial Boundary Months in Order Date Coverage | `olist_orders_dataset` | First 3 months: {'2016-09': 4, '2016-10': 324, '2016-12': 1}; Last 3 months: {'2018-08': 6512, '2018-09': 16, '2018-10': 4}. | Incomplete edge months distort MoM growth rates and trend charts if not flagged. |
| **Low** | Source Column Name Typos | `olist_products_dataset` | Misspelled column names verified in actual CSV: ['product_name_lenght', 'product_description_lenght']. | Minor schema hygiene issue; standardize names in Phase 4/5 staging layer. |
| **Low** | Optional Review Text Missingness | `olist_order_reviews_dataset` | review_comment_title null: 87,656 (88.34%); review_comment_message null: 58,247 (58.70%). | Expected optional free-text fields; does not block rating KPIs. |
| **Low** | Unmatched Zip Prefixes in Geolocation Lookup | `customers / sellers vs geolocation` | Customers unmatched zip prefixes: 157 (278 rows); Sellers unmatched zip prefixes: 7 (7 rows). | Minor mapping loss for map plots; state/city attributes remain available directly on tables. |
| **Low** | Missing Order Payment Record | `olist_orders_dataset / olist_order_payments_dataset` | 1 order(s) have no payment record. | Inspect during Phase 3 cleaning strategy; negligible volume impact. |

---

## 3. Missing-Value Analysis

| Table | Column | Null Count | Null % | Empty String (Raw) |
| --- | --- | ---: | ---: | ---: |
| `olist_order_reviews_dataset` | `review_comment_title` | 87,656 | 88.34% | 87,656 |
| `olist_order_reviews_dataset` | `review_comment_message` | 58,247 | 58.70% | 58,247 |
| `olist_orders_dataset` | `order_approved_at` | 160 | 0.16% | 160 |
| `olist_orders_dataset` | `order_delivered_carrier_date` | 1,783 | 1.79% | 1,783 |
| `olist_orders_dataset` | `order_delivered_customer_date` | 2,965 | 2.98% | 2,965 |
| `olist_products_dataset` | `product_category_name` | 610 | 1.85% | 610 |
| `olist_products_dataset` | `product_name_lenght` | 610 | 1.85% | 610 |
| `olist_products_dataset` | `product_description_lenght` | 610 | 1.85% | 610 |
| `olist_products_dataset` | `product_photos_qty` | 610 | 1.85% | 610 |
| `olist_products_dataset` | `product_weight_g` | 2 | 0.01% | 2 |
| `olist_products_dataset` | `product_length_cm` | 2 | 0.01% | 2 |
| `olist_products_dataset` | `product_height_cm` | 2 | 0.01% | 2 |
| `olist_products_dataset` | `product_width_cm` | 2 | 0.01% | 2 |

### Missing Delivery Dates by Order Status (`olist_orders_dataset`)

| Order Status | Missing `approved_at` | Missing `delivered_carrier_date` | Missing `delivered_customer_date` |
| --- | ---: | ---: | ---: |
| `approved` | 0 | 2 | 2 |
| `canceled` | 141 | 550 | 619 |
| `created` | 5 | 5 | 5 |
| `delivered` | 14 | 2 | 8 |
| `invoiced` | 0 | 314 | 314 |
| `processing` | 0 | 301 | 301 |
| `shipped` | 0 | 0 | 1,107 |
| `unavailable` | 0 | 609 | 609 |

---

## 4. Duplicate & Candidate Key Analysis

| Table | Total Rows | Exact Duplicate Rows | Duplicate % | Single-Column Unique PK(s) | Composite Key Check(s) |
| --- | ---: | ---: | ---: | --- | --- |
| `olist_customers_dataset` | 99,441 | 0 | 0.00% | `customer_id` | (customer_id)→UNIQUE; (customer_unique_id)→NOT unique (3345 dups) |
| `olist_geolocation_dataset` | 1,000,163 | 261,831 | 26.18% | None | (geolocation_zip_code_prefix)→NOT unique (981148 dups); (geolocation_zip_code_prefix, geolocation_lat, geolocation_lng)→NOT unique (280009 dups) |
| `olist_order_items_dataset` | 112,650 | 0 | 0.00% | None | (order_id, order_item_id)→UNIQUE |
| `olist_order_payments_dataset` | 103,886 | 0 | 0.00% | None | (order_id, payment_sequential)→UNIQUE |
| `olist_order_reviews_dataset` | 99,224 | 0 | 0.00% | None | (review_id)→NOT unique (814 dups); (review_id, order_id)→UNIQUE; (order_id)→NOT unique (551 dups) |
| `olist_orders_dataset` | 99,441 | 0 | 0.00% | `order_id`, `customer_id` | (order_id)→UNIQUE |
| `olist_products_dataset` | 32,951 | 0 | 0.00% | `product_id` | (product_id)→UNIQUE |
| `olist_sellers_dataset` | 3,095 | 0 | 0.00% | `seller_id` | (seller_id)→UNIQUE |
| `product_category_name_translation` | 71 | 0 | 0.00% | `product_category_name`, `product_category_name_english` | (product_category_name)→UNIQUE |

---

## 5. Relationship & Referential Integrity Analysis

| Relationship | Child Distinct | Parent Distinct | Orphan Keys | Orphan Rows | Match Rate | Cardinality | Max Child/Key |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| `orders.customer_id -> customers.customer_id` | 99,441 | 99,441 | 0 | 0 | 100.00% | 1:1 | 1 |
| `order_items.order_id -> orders.order_id` | 98,666 | 99,441 | 0 | 0 | 100.00% | N:1 (parent 1:N child) | 21 |
| `order_items.product_id -> products.product_id` | 32,951 | 32,951 | 0 | 0 | 100.00% | N:1 (parent 1:N child) | 527 |
| `order_items.seller_id -> sellers.seller_id` | 3,095 | 3,095 | 0 | 0 | 100.00% | N:1 (parent 1:N child) | 2,033 |
| `order_payments.order_id -> orders.order_id` | 99,440 | 99,441 | 0 | 0 | 100.00% | N:1 (parent 1:N child) | 29 |
| `order_reviews.order_id -> orders.order_id` | 98,673 | 99,441 | 0 | 0 | 100.00% | N:1 (parent 1:N child) | 3 |
| `products.product_category_name -> category_translation.product_category_name` | 73 | 71 | 2 | 13 | 99.96% | N:1 (parent 1:N child) | 3,029 |
| `customers(raw_zip).customer_zip_code_prefix -> geolocation(raw_zip).geolocation_zip_code_prefix` | 14,994 | 19,015 | 157 | 278 | 99.72% | M:N (duplicates on both sides) | 142 |
| `sellers(raw_zip).seller_zip_code_prefix -> geolocation(raw_zip).geolocation_zip_code_prefix` | 2,246 | 19,015 | 7 | 7 | 99.77% | M:N (duplicates on both sides) | 49 |

### `customer_id` vs `customer_unique_id`

- Total `customers` rows: **99,441**
- Distinct `customer_id`: **99,441** (strictly 1:1 with `orders`)
- Distinct `customer_unique_id`: **96,096**
- Unique customers with 1 order: **93,099**
- Unique customers with ≥ 2 orders: **2,997** (**3.12%** across all order statuses)
- Max orders per unique customer: **17**
- Order count distribution (top counts): `{'1': 93099, '2': 2745, '3': 203, '4': 30, '5': 8, '6': 6, '7': 3, '9': 1, '17': 1}`

### Review Key Relationships

- Total review rows: **99,224** | Distinct `review_id`: **98,410**
- Duplicated `review_id` values: **789** (1,603 rows; max 3 orders per `review_id`)
- Orders with > 1 review: **547** (max 3 reviews per order)
- Composite `(review_id, order_id)` strictly unique: **True**

### Join Fan-Out Simulation (`order_id` Grain)

- Total orders: **99,441**
- Orders with multiple items: **9,803** | multiple payments: **2,961** | multiple reviews: **547**
- Orders missing items: **775** (`{'unavailable': 603, 'canceled': 164, 'created': 5, 'invoiced': 2, 'shipped': 1}`)
- Orders missing payments: **1** | missing reviews: **768**
- Naive `orders × items × payments × reviews` join row count: **119,143** (**1.1981×** orders; max **63** rows for a single order)

---

## 6. Financial Reconciliation & Anomaly Details

### `order_items` vs `order_payments` Reconciliation (Orders in Both Tables)

- Orders present in both tables: **98,665**
- Sum of `price`: **13,591,508.73 BRL**
- Sum of `freight_value`: **2,251,901.05 BRL**
- Sum of `price + freight_value`: **15,843,409.78 BRL**
- Sum of `payment_value`: **15,846,280.17 BRL**
- Net difference (`payment_value - (price + freight)`): **2,870.39 BRL**
- Match within ±0.01 BRL: **98,276** | Differ > 0.01 BRL: **389** | Differ > 1.00 BRL: **249**
- Max absolute order-level difference: **182.81 BRL**

### Value & Format Anomalies

- `order_items.price <= 0`: **0**
- `order_items.freight_value < 0`: **0** | `== 0`: **383**
- `order_payments.payment_value == 0`: **9** | `< 0`: **0**
- `order_payments.payment_installments == 0`: **2** | `> 12`: **185**
- `order_payments.payment_type == 'not_defined'`: **3**
- `products.product_weight_g == 0`: **4** | `< 0`: **0**
- `order_reviews.review_score` outside 1–5: **0**
- `order_reviews` `answer < creation`: **0**
- Untranslated product category names: **['pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos']** (13 products)
- Null product category rows: **610**
- Geolocation coordinate range: lat `[-36.6054, 45.0659]`, lng `[-101.4668, 121.1054]` (31 lat / 26 lng outside approx Brazil bounds)
- Chronological timestamp inversions: `approved < purchase`=0, `carrier < approved`=1359, `carrier < purchase`=166, `delivered < carrier`=23, `delivered < purchase`=0

### Leading-Zero Postal Code Checks

| Table | Total Rows | Length != 5 | Non-Digit | Leading-Zero Rows | Leading-Zero % |
| --- | ---: | ---: | ---: | ---: | ---: |
| `customers` | 99,441 | 0 | 0 | 23,995 | 24.13% |
| `sellers` | 3,095 | 0 | 0 | 1,027 | 33.18% |
| `geolocation` | 1,000,163 | 0 | 0 | 245,733 | 24.57% |

---

## 7. Numerical Outliers Summary (IQR Method)

| Table | Column | Count | Min | Median | Mean | P99 | Max | IQR Outliers |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `olist_geolocation_dataset` | `geolocation_lat` | 1,000,163 | -36.61 | -22.92 | -21.18 | -2.50 | 45.07 | 168,240 |
| `olist_geolocation_dataset` | `geolocation_lng` | 1,000,163 | -101.47 | -46.64 | -46.39 | -34.94 | 121.11 | 42,348 |
| `olist_order_items_dataset` | `price` | 112,650 | 0.85 | 74.99 | 120.65 | 890.00 | 6,735.00 | 8,427 |
| `olist_order_items_dataset` | `freight_value` | 112,650 | 0.00 | 16.26 | 19.99 | 84.52 | 409.68 | 12,134 |
| `olist_order_payments_dataset` | `payment_sequential` | 103,886 | 1.00 | 1.00 | 1.09 | 3.00 | 29.00 | 4,526 |
| `olist_order_payments_dataset` | `payment_installments` | 103,886 | 0.00 | 1.00 | 2.85 | 10.00 | 24.00 | 6,313 |
| `olist_order_payments_dataset` | `payment_value` | 103,886 | 0.00 | 100.00 | 154.10 | 1,039.92 | 13,664.08 | 7,981 |
| `olist_order_reviews_dataset` | `review_score` | 99,224 | 1.00 | 5.00 | 4.09 | 5.00 | 5.00 | 14,575 |
| `olist_products_dataset` | `product_name_lenght` | 32,341 | 5.00 | 51.00 | 48.48 | 63.00 | 76.00 | 290 |
| `olist_products_dataset` | `product_description_lenght` | 32,341 | 4.00 | 595.00 | 771.50 | 3,286.20 | 3,992.00 | 2,078 |
| `olist_products_dataset` | `product_photos_qty` | 32,341 | 1.00 | 1.00 | 2.19 | 8.00 | 20.00 | 849 |
| `olist_products_dataset` | `product_weight_g` | 32,949 | 0.00 | 700.00 | 2,276.47 | 22,538.00 | 40,425.00 | 4,551 |
| `olist_products_dataset` | `product_length_cm` | 32,949 | 7.00 | 25.00 | 30.82 | 100.00 | 105.00 | 1,380 |
| `olist_products_dataset` | `product_height_cm` | 32,949 | 2.00 | 13.00 | 16.94 | 69.00 | 105.00 | 1,892 |
| `olist_products_dataset` | `product_width_cm` | 32,949 | 6.00 | 20.00 | 23.20 | 63.00 | 118.00 | 912 |
