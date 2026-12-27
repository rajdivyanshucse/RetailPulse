# Cleaning Audit Report — RetailPulse AI

**Phase:** Phase 3 — Data Cleaning & Preprocessing  
**Run Timestamp (UTC):** 2026-12-27T14:40:05+00:00  
**Overall Status:** **PASS**  
**Raw Source Integrity (SHA-256 Unchanged):** **True**  
**Timezone Assumption:** Naive local timestamps preserved as provided by Olist (no timezone offset in source CSV; no UTC conversion or guessing applied). Date-only vs timestamp-level comparisons are kept distinct because order_estimated_delivery_date is stored at 00:00:00.  

---

## 1. Before vs After Summary by Dataset

| Dataset | Raw File | Clean File | Original Rows | Cleaned Rows | Rows Removed | Duplicates Before | Duplicates After | Orig Cols | Clean Cols |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `product_category_translation` | `product_category_name_translation.csv` | `product_category_translation_clean.csv` | 71 | 71 | 0 | 0 | 0 | 2 | 2 |
| `customers` | `olist_customers_dataset.csv` | `customers_clean.csv` | 99,441 | 99,441 | 0 | 0 | 0 | 5 | 5 |
| `sellers` | `olist_sellers_dataset.csv` | `sellers_clean.csv` | 3,095 | 3,095 | 0 | 0 | 0 | 4 | 4 |
| `products` | `olist_products_dataset.csv` | `products_clean.csv` | 32,951 | 32,951 | 0 | 0 | 0 | 9 | 12 |
| `geolocation` | `olist_geolocation_dataset.csv` | `geolocation_clean.csv` | 1,000,163 | 738,332 | 261,831 | 261,831 | 0 | 5 | 7 |
| `orders` | `olist_orders_dataset.csv` | `orders_clean.csv` | 99,441 | 99,441 | 0 | 0 | 0 | 8 | 15 |
| `order_items` | `olist_order_items_dataset.csv` | `order_items_clean.csv` | 112,650 | 112,650 | 0 | 0 | 0 | 7 | 10 |
| `order_payments` | `olist_order_payments_dataset.csv` | `order_payments_clean.csv` | 103,886 | 103,886 | 0 | 0 | 0 | 5 | 9 |
| `order_reviews` | `olist_order_reviews_dataset.csv` | `order_reviews_clean.csv` | 99,224 | 99,224 | 0 | 0 | 0 | 7 | 11 |

---

## 2. Per-Dataset Audit Details

### `product_category_translation` (`product_category_translation_clean.csv`)

- **Rows:** 71 → 71 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Cast categorical columns: ['product_category_name', 'product_category_name_english']; Preserved original Portuguese and English category mappings
- **Issues Intentionally Preserved:** Unmatched product categories not invented: ['pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos']

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| *(none)* | 0 | 0 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `product_category_name` | `str` | `category` |
| `product_category_name_english` | `str` | `category` |

### `customers` (`customers_clean.csv`)

- **Rows:** 99,441 → 99,441 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Standardized IDs as trimmed strings: ['customer_id', 'customer_unique_id']; Preserved 5-char zero-padded ZIP strings: ['customer_zip_code_prefix']; Normalized city (trim/lower) and state (trim/upper); Cast categorical columns: ['customer_state']
- **Issues Intentionally Preserved:** Repeated customer_unique_id rows preserved for retention analysis

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| *(none)* | 0 | 0 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `customer_id` | `str` | `string` |
| `customer_unique_id` | `str` | `string` |
| `customer_zip_code_prefix` | `str` | `string` |
| `customer_city` | `str` | `string` |
| `customer_state` | `str` | `category` |

### `sellers` (`sellers_clean.csv`)

- **Rows:** 3,095 → 3,095 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Standardized IDs as trimmed strings: ['seller_id']; Preserved 5-char zero-padded ZIP strings: ['seller_zip_code_prefix']; Normalized city (trim/lower) and state (trim/upper); Cast categorical columns: ['seller_state']
- **Issues Intentionally Preserved:** All seller rows and 5-char ZIP strings preserved

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| *(none)* | 0 | 0 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `seller_id` | `str` | `string` |
| `seller_zip_code_prefix` | `str` | `string` |
| `seller_city` | `str` | `string` |
| `seller_state` | `str` | `category` |

### `products` (`products_clean.csv`)

- **Rows:** 32,951 → 32,951 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Standardized IDs as trimmed strings: ['product_id']; Cast categorical columns: ['product_category_name']; Standardized numeric dtypes (float64=[], Int64=['product_name_lenght', 'product_description_lenght', 'product_photos_qty', 'product_weight_g', 'product_length_cm', 'product_height_cm', 'product_width_cm']); Added flag_category_missing, flag_category_untranslated, flag_weight_le_zero
- **Issues Intentionally Preserved:** 610 null categories and 13 untranslated products preserved; Source column spelling preserved: ['product_name_lenght', 'product_description_lenght']; 4 zero-weight products preserved

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| `product_category_name` | 610 | 610 |
| `product_description_lenght` | 610 | 610 |
| `product_height_cm` | 2 | 2 |
| `product_length_cm` | 2 | 2 |
| `product_name_lenght` | 610 | 610 |
| `product_photos_qty` | 610 | 610 |
| `product_weight_g` | 2 | 2 |
| `product_width_cm` | 2 | 2 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `product_id` | `str` | `string` |
| `product_category_name` | `str` | `category` |
| `product_name_lenght` | `str` | `Int64` |
| `product_description_lenght` | `str` | `Int64` |
| `product_photos_qty` | `str` | `Int64` |
| `product_weight_g` | `str` | `Int64` |
| `product_length_cm` | `str` | `Int64` |
| `product_height_cm` | `str` | `Int64` |
| `product_width_cm` | `str` | `Int64` |
| `flag_category_missing` | `(derived)` | `bool` |
| `flag_category_untranslated` | `(derived)` | `bool` |
| `flag_weight_le_zero` | `(derived)` | `bool` |

### `geolocation` (`geolocation_clean.csv`)

- **Rows:** 1,000,163 → 738,332 (removed: 261,831)
- **Exclusion Reason:** Removed 261,831 exact duplicate rows across all 5 columns.
- **Transformations Performed:** Preserved 5-char zero-padded ZIP strings: ['geolocation_zip_code_prefix']; Normalized city (trim/lower) and state (trim/upper); Added geolocation_city_normalized (ASCII-folded, original preserved); Cast categorical columns: ['geolocation_state']; Standardized numeric dtypes (float64=['geolocation_lat', 'geolocation_lng'], Int64=[]); Removed 261,831 exact duplicate rows; Added flag_outside_brazil_bounds (no rows deleted)
- **Issues Intentionally Preserved:** 27 rows outside approx Brazil bounds preserved & flagged; Multiple coordinate rows per ZIP prefix preserved

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| *(none)* | 0 | 0 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `geolocation_zip_code_prefix` | `str` | `string` |
| `geolocation_lat` | `str` | `float64` |
| `geolocation_lng` | `str` | `float64` |
| `geolocation_city` | `str` | `string` |
| `geolocation_state` | `str` | `category` |
| `geolocation_city_normalized` | `(derived)` | `string` |
| `flag_outside_brazil_bounds` | `(derived)` | `bool` |

### `orders` (`orders_clean.csv`)

- **Rows:** 99,441 → 99,441 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Standardized IDs as trimmed strings: ['order_id', 'customer_id']; Cast categorical columns: ['order_status']; Parsed timestamps (naive local, NaT preserved): ['order_purchase_timestamp', 'order_approved_at', 'order_delivered_carrier_date', 'order_delivered_customer_date', 'order_estimated_delivery_date']; Added chronological sequence & delivered-missing-timestamp flags
- **Issues Intentionally Preserved:** 1,382 orders with timestamp inversions preserved & flagged; 23 delivered orders missing milestone timestamp(s); All order statuses preserved (including canceled/unavailable); Estimated delivery midnight timestamps preserved (99,441 rows)

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| `order_approved_at` | 160 | 160 |
| `order_delivered_carrier_date` | 1,783 | 1,783 |
| `order_delivered_customer_date` | 2,965 | 2,965 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `order_id` | `str` | `string` |
| `customer_id` | `str` | `string` |
| `order_status` | `str` | `category` |
| `order_purchase_timestamp` | `str` | `datetime64[us]` |
| `order_approved_at` | `str` | `datetime64[us]` |
| `order_delivered_carrier_date` | `str` | `datetime64[us]` |
| `order_delivered_customer_date` | `str` | `datetime64[us]` |
| `order_estimated_delivery_date` | `str` | `datetime64[us]` |
| `flag_approved_before_purchase` | `(derived)` | `bool` |
| `flag_carrier_before_approved` | `(derived)` | `bool` |
| `flag_carrier_before_purchase` | `(derived)` | `bool` |
| `flag_delivered_before_carrier` | `(derived)` | `bool` |
| `flag_delivered_before_purchase` | `(derived)` | `bool` |
| `flag_has_chronology_issue` | `(derived)` | `bool` |
| `flag_delivered_missing_timestamp` | `(derived)` | `boolean` |

### `order_items` (`order_items_clean.csv`)

- **Rows:** 112,650 → 112,650 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Standardized IDs as trimmed strings: ['order_id', 'order_item_id', 'product_id', 'seller_id']; Parsed timestamps (naive local, NaT preserved): ['shipping_limit_date']; Standardized numeric dtypes (float64=['price', 'freight_value'], Int64=[]); Added price/freight anomaly flags (freight kept separate from price)
- **Issues Intentionally Preserved:** 383 rows with freight_value == 0 preserved & flagged; Multiple line items per order preserved

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| *(none)* | 0 | 0 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `order_id` | `str` | `string` |
| `order_item_id` | `str` | `string` |
| `product_id` | `str` | `string` |
| `seller_id` | `str` | `string` |
| `shipping_limit_date` | `str` | `datetime64[us]` |
| `price` | `str` | `float64` |
| `freight_value` | `str` | `float64` |
| `flag_price_le_zero` | `(derived)` | `bool` |
| `flag_freight_negative` | `(derived)` | `bool` |
| `flag_freight_zero` | `(derived)` | `bool` |

### `order_payments` (`order_payments_clean.csv`)

- **Rows:** 103,886 → 103,886 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Standardized IDs as trimmed strings: ['order_id']; Cast categorical columns: ['payment_type']; Standardized numeric dtypes (float64=['payment_value'], Int64=['payment_sequential', 'payment_installments']); Added payment anomaly flags (split payments preserved)
- **Issues Intentionally Preserved:** payment_value==0: 9, installments==0: 2, not_defined: 3; Multiple payment records per order preserved

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| *(none)* | 0 | 0 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `order_id` | `str` | `string` |
| `payment_sequential` | `str` | `Int64` |
| `payment_type` | `str` | `category` |
| `payment_installments` | `str` | `Int64` |
| `payment_value` | `str` | `float64` |
| `flag_payment_value_le_zero` | `(derived)` | `bool` |
| `flag_installments_zero` | `(derived)` | `bool` |
| `flag_payment_type_not_defined` | `(derived)` | `bool` |
| `flag_high_installments` | `(derived)` | `bool` |

### `order_reviews` (`order_reviews_clean.csv`)

- **Rows:** 99,224 → 99,224 (removed: 0)
- **Exclusion Reason:** No rows removed.
- **Transformations Performed:** Standardized IDs as trimmed strings: ['review_id', 'order_id']; Parsed timestamps (naive local, NaT preserved): ['review_creation_date', 'review_answer_timestamp']; Standardized numeric dtypes (float64=[], Int64=['review_score']); Added review comment presence, score validity, and chronology flags
- **Issues Intentionally Preserved:** Duplicate review_id rows (814) and multi-review orders (551) preserved under composite key (review_id, order_id); Null review titles/messages preserved

**Null Values Before & After (Columns with Nulls Only):**

| Column | Nulls Before | Nulls After |
| --- | ---: | ---: |
| `review_comment_message` | 58,247 | 58,247 |
| `review_comment_title` | 87,656 | 87,656 |

**Datatype Changes (Raw Text Load → Cleaned Typed):**

| Column | Before | After |
| --- | --- | --- |
| `review_id` | `str` | `string` |
| `order_id` | `str` | `string` |
| `review_score` | `str` | `Int64` |
| `review_creation_date` | `str` | `datetime64[us]` |
| `review_answer_timestamp` | `str` | `datetime64[us]` |
| `flag_answer_before_creation` | `(derived)` | `bool` |
| `flag_invalid_review_score` | `(derived)` | `bool` |
| `flag_has_comment_title` | `(derived)` | `boolean` |
| `flag_has_comment_message` | `(derived)` | `boolean` |

---

## 3. Validation Checks Summary

- **PASS:** 57  |  **WARN (preserved source anomalies):** 2  |  **FAIL:** 0

| Check | Status | Detail |
| --- | --- | --- |
| `product_category_translation.zero_unexpected_row_loss` | **PASS** | raw=71, clean=71, removed=0 |
| `product_category_translation.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `product_category_translation.primary_key_unique` | **PASS** | pk=['product_category_name'], null_keys=0, dup_keys=0 |
| `customers.zero_unexpected_row_loss` | **PASS** | raw=99,441, clean=99,441, removed=0 |
| `customers.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `customers.primary_key_unique` | **PASS** | pk=['customer_id'], null_keys=0, dup_keys=0 |
| `customers.customer_id_is_string` | **PASS** | dtype=string |
| `customers.customer_unique_id_is_string` | **PASS** | dtype=string |
| `customers.customer_zip_code_prefix_format_5_digits` | **PASS** | bad_len=0, bad_digit=0, leading_zeros=23,995 |
| `sellers.zero_unexpected_row_loss` | **PASS** | raw=3,095, clean=3,095, removed=0 |
| `sellers.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `sellers.primary_key_unique` | **PASS** | pk=['seller_id'], null_keys=0, dup_keys=0 |
| `sellers.seller_id_is_string` | **PASS** | dtype=string |
| `sellers.seller_zip_code_prefix_format_5_digits` | **PASS** | bad_len=0, bad_digit=0, leading_zeros=1,027 |
| `products.zero_unexpected_row_loss` | **PASS** | raw=32,951, clean=32,951, removed=0 |
| `products.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `products.primary_key_unique` | **PASS** | pk=['product_id'], null_keys=0, dup_keys=0 |
| `products.product_id_is_string` | **PASS** | dtype=string |
| `geolocation.row_loss_matches_exact_dups` | **PASS** | raw=1,000,163, clean=738,332, removed=261,831, expected_dups=261,831 |
| `geolocation.zero_exact_duplicates_after` | **PASS** | remaining_exact_duplicates=0 |
| `geolocation.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `geolocation.geolocation_zip_code_prefix_format_5_digits` | **PASS** | bad_len=0, bad_digit=0, leading_zeros=158,832 |
| `orders.zero_unexpected_row_loss` | **PASS** | raw=99,441, clean=99,441, removed=0 |
| `orders.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `orders.primary_key_unique` | **PASS** | pk=['order_id'], null_keys=0, dup_keys=0 |
| `orders.order_id_is_string` | **PASS** | dtype=string |
| `orders.customer_id_is_string` | **PASS** | dtype=string |
| `order_items.zero_unexpected_row_loss` | **PASS** | raw=112,650, clean=112,650, removed=0 |
| `order_items.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `order_items.primary_key_unique` | **PASS** | pk=['order_id', 'order_item_id'], null_keys=0, dup_keys=0 |
| `order_items.order_id_is_string` | **PASS** | dtype=string |
| `order_items.order_item_id_is_string` | **PASS** | dtype=string |
| `order_items.product_id_is_string` | **PASS** | dtype=string |
| `order_items.seller_id_is_string` | **PASS** | dtype=string |
| `order_payments.zero_unexpected_row_loss` | **PASS** | raw=103,886, clean=103,886, removed=0 |
| `order_payments.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `order_payments.primary_key_unique` | **PASS** | pk=['order_id', 'payment_sequential'], null_keys=0, dup_keys=0 |
| `order_payments.order_id_is_string` | **PASS** | dtype=string |
| `order_reviews.zero_unexpected_row_loss` | **PASS** | raw=99,224, clean=99,224, removed=0 |
| `order_reviews.original_columns_preserved` | **PASS** | missing_original_cols=[] |
| `order_reviews.primary_key_unique` | **PASS** | pk=['review_id', 'order_id'], null_keys=0, dup_keys=0 |
| `order_reviews.review_id_is_string` | **PASS** | dtype=string |
| `order_reviews.order_id_is_string` | **PASS** | dtype=string |
| `orders.expected_order_statuses` | **PASS** | unexpected=[] |
| `orders.chronology_inversions_flagged` | **WARN** | flagged_chronology_inversions=1,382 (preserved and flagged) |
| `order_items.no_negative_price_or_freight` | **PASS** | price<=0: 0, freight<0: 0 |
| `order_payments.expected_payment_types` | **PASS** | unexpected=[] |
| `order_payments.no_negative_payment_value` | **PASS** | payment_value<0: 0, ==0: 9 (preserved) |
| `order_reviews.valid_review_scores_1_to_5` | **PASS** | invalid_scores=0 |
| `fk.orders.customer_id -> customers.customer_id` | **PASS** | match_rate=100.00%, orphans=0, cardinality=1:1 |
| `fk.order_items.order_id -> orders.order_id` | **PASS** | match_rate=100.00%, orphans=0, cardinality=N:1 (parent 1:N child) |
| `fk.order_items.product_id -> products.product_id` | **PASS** | match_rate=100.00%, orphans=0, cardinality=N:1 (parent 1:N child) |
| `fk.order_items.seller_id -> sellers.seller_id` | **PASS** | match_rate=100.00%, orphans=0, cardinality=N:1 (parent 1:N child) |
| `fk.order_payments.order_id -> orders.order_id` | **PASS** | match_rate=100.00%, orphans=0, cardinality=N:1 (parent 1:N child) |
| `fk.order_reviews.order_id -> orders.order_id` | **PASS** | match_rate=100.00%, orphans=0, cardinality=N:1 (parent 1:N child) |
| `fk.products.product_category_name -> product_category_translation` | **WARN** | untranslated_categories=2 (13 product rows; preserved without inventing translations) |
| `csv_roundtrip.customers.customer_zip_code_prefix_leading_zeros` | **PASS** | leading_zero_rows=23,995, len_not_5=0 |
| `csv_roundtrip.sellers.seller_zip_code_prefix_leading_zeros` | **PASS** | leading_zero_rows=1,027, len_not_5=0 |
| `csv_roundtrip.geolocation.geolocation_zip_code_prefix_leading_zeros` | **PASS** | leading_zero_rows=158,832, len_not_5=0 |

## 4. Multi-Record Relationship Preservation

- Unique `customer_id`: **99,441** | Unique `customer_unique_id`: **96,096** (repeated customer rows preserved: **3,345**)
- Orders with multiple items preserved: **9,803**
- Orders with multiple payments preserved: **2,961**
- Orders with multiple reviews preserved: **547**
