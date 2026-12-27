# Dataset Dictionary (Verified Against Acquired CSVs) — RetailPulse AI

**Phase:** Phase 2 — Data Acquisition & Initial Profiling  
**Source:** Official Olist Brazilian E-Commerce Public Dataset (`data/raw/*.csv`)  
**Note:** All row counts, data types, null counts, unique counts, and key statuses below were computed directly from the acquired raw CSV files.

---

## Table Summary

| Table | Rows | Columns | Exact Duplicates | Single-Col Candidate PK |
| --- | ---: | ---: | ---: | --- |
| `olist_customers_dataset` | 99,441 | 5 | 0 | `customer_id` |
| `olist_geolocation_dataset` | 1,000,163 | 5 | 261,831 | None (composite/non-unique) |
| `olist_order_items_dataset` | 112,650 | 7 | 0 | None (composite/non-unique) |
| `olist_order_payments_dataset` | 103,886 | 5 | 0 | None (composite/non-unique) |
| `olist_order_reviews_dataset` | 99,224 | 7 | 0 | None (composite/non-unique) |
| `olist_orders_dataset` | 99,441 | 8 | 0 | `order_id`, `customer_id` |
| `olist_products_dataset` | 32,951 | 9 | 0 | `product_id` |
| `olist_sellers_dataset` | 3,095 | 4 | 0 | `seller_id` |
| `product_category_name_translation` | 71 | 2 | 0 | `product_category_name`, `product_category_name_english` |

---

## `olist_customers_dataset`

*Customer records linked to orders, including order-scoped and person-level IDs plus zip/city/state.*

- **Rows:** 99,441  |  **Columns:** 5  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_customers_dataset` | `customer_id` | `str` | Order-scoped customer identifier referenced by orders. | 0 | 99,441 | PK candidate (unique, non-null) | — |
| `olist_customers_dataset` | `customer_unique_id` | `str` | Identifier representing a unique customer across multiple orders. | 0 | 96,096 | FK / non-unique ID | — |
| `olist_customers_dataset` | `customer_zip_code_prefix` | `int64` | First 5 digits of customer Brazilian postal code (CEP). | 0 | 14,994 | FK / non-unique ID | Has 23,995 leading-zero values — load as string |
| `olist_customers_dataset` | `customer_city` | `str` | Customer city name. | 0 | 4,119 | Attribute / measure | — |
| `olist_customers_dataset` | `customer_state` | `str` | Customer 2-letter Brazilian state code. | 0 | 27 | Attribute / measure | — |

---

## `olist_geolocation_dataset`

*Brazilian zip code prefix coordinate points (latitude/longitude, city, state).*

- **Rows:** 1,000,163  |  **Columns:** 5  |  **Exact Duplicate Rows:** 261,831

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_geolocation_dataset` | `geolocation_zip_code_prefix` | `int64` | First 5 digits of Brazilian postal code (CEP). | 0 | 19,015 | FK / non-unique ID | Has 245,733 leading-zero values — load as string |
| `olist_geolocation_dataset` | `geolocation_lat` | `float64` | Latitude coordinate associated with the zip code prefix. | 0 | 717,372 | Attribute / measure | Min=-36.6054, Med=-22.9194, Max=45.0659 |
| `olist_geolocation_dataset` | `geolocation_lng` | `float64` | Longitude coordinate associated with the zip code prefix. | 0 | 717,615 | Attribute / measure | Min=-101.4668, Med=-46.6379, Max=121.1054 |
| `olist_geolocation_dataset` | `geolocation_city` | `str` | City name associated with the coordinate record. | 0 | 8,011 | Attribute / measure | — |
| `olist_geolocation_dataset` | `geolocation_state` | `str` | 2-letter Brazilian state code. | 0 | 27 | Attribute / measure | — |

---

## `olist_order_items_dataset`

*Line-item details for each order including product, seller, shipping limit, item price, and freight value.*

- **Rows:** 112,650  |  **Columns:** 7  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_order_items_dataset` | `order_id` | `str` | Order header identifier. | 0 | 98,666 | Composite PK member | — |
| `olist_order_items_dataset` | `order_item_id` | `int64` | Sequential item index within an order (1-based). | 0 | 21 | Composite PK member | — |
| `olist_order_items_dataset` | `product_id` | `str` | Product identifier purchased in this line item. | 0 | 32,951 | FK / non-unique ID | — |
| `olist_order_items_dataset` | `seller_id` | `str` | Seller identifier fulfilling this line item. | 0 | 3,095 | FK / non-unique ID | — |
| `olist_order_items_dataset` | `shipping_limit_date` | `str` | Seller deadline for handing the item to the logistics carrier. | 0 | 93,318 | Attribute / measure | Range: 2016-09-19 00:15:34 to 2020-04-09 22:35:08 |
| `olist_order_items_dataset` | `price` | `float64` | Unit item price excluding freight (BRL). | 0 | 5,968 | Attribute / measure | Min=0.85, Med=74.99, Max=6735.0 |
| `olist_order_items_dataset` | `freight_value` | `float64` | Shipping/freight charge allocated to this item (BRL). | 0 | 6,999 | Attribute / measure | Min=0.0, Med=16.26, Max=409.68 |

---

## `olist_order_payments_dataset`

*Payment transactions per order covering sequence, method, installments, and payment value.*

- **Rows:** 103,886  |  **Columns:** 5  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_order_payments_dataset` | `order_id` | `str` | Order header identifier. | 0 | 99,440 | Composite PK member | — |
| `olist_order_payments_dataset` | `payment_sequential` | `int64` | Sequential index for payment instruments applied to an order. | 0 | 29 | Composite PK member | Min=1.0, Med=1.0, Max=29.0 |
| `olist_order_payments_dataset` | `payment_type` | `str` | Payment method label (e.g., credit_card, boleto, voucher, debit_card). | 0 | 5 | Attribute / measure | — |
| `olist_order_payments_dataset` | `payment_installments` | `int64` | Number of installment payments selected by the customer. | 0 | 24 | Attribute / measure | Min=0.0, Med=1.0, Max=24.0 |
| `olist_order_payments_dataset` | `payment_value` | `float64` | Transaction payment amount recorded for this instrument (BRL). | 0 | 29,077 | Attribute / measure | Min=0.0, Med=100.0, Max=13664.08 |

---

## `olist_order_reviews_dataset`

*Customer review scores, optional comment text, and review creation/answer timestamps.*

- **Rows:** 99,224  |  **Columns:** 7  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_order_reviews_dataset` | `review_id` | `str` | Identifier for the customer review submission. | 0 | 98,410 | Composite PK member | — |
| `olist_order_reviews_dataset` | `order_id` | `str` | Order header identifier linked to the review. | 0 | 98,673 | Composite PK member | — |
| `olist_order_reviews_dataset` | `review_score` | `int64` | Customer satisfaction score on a 1–5 scale. | 0 | 5 | Attribute / measure | Min=1.0, Med=5.0, Max=5.0 |
| `olist_order_reviews_dataset` | `review_comment_title` | `str` | Optional short title written by the customer. | 87,656 | 4,527 | Attribute / measure | 88.34% null |
| `olist_order_reviews_dataset` | `review_comment_message` | `str` | Optional free-text review comment written by the customer. | 58,247 | 36,159 | Attribute / measure | 58.70% null |
| `olist_order_reviews_dataset` | `review_creation_date` | `str` | Timestamp when the review survey was created/sent. | 0 | 636 | Attribute / measure | Range: 2016-10-02 00:00:00 to 2018-08-31 00:00:00 |
| `olist_order_reviews_dataset` | `review_answer_timestamp` | `str` | Timestamp when the customer submitted the review response. | 0 | 98,248 | Attribute / measure | Range: 2016-10-07 18:32:28 to 2018-10-29 12:27:35 |

---

## `olist_orders_dataset`

*Order header lifecycle records including customer reference, status, and milestone timestamps.*

- **Rows:** 99,441  |  **Columns:** 8  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_orders_dataset` | `order_id` | `str` | Unique order header identifier. | 0 | 99,441 | PK candidate (unique, non-null) | — |
| `olist_orders_dataset` | `customer_id` | `str` | Order-scoped customer identifier linking to customers. | 0 | 99,441 | PK candidate (unique, non-null) | — |
| `olist_orders_dataset` | `order_status` | `str` | Current fulfillment lifecycle status of the order. | 0 | 8 | Attribute / measure | — |
| `olist_orders_dataset` | `order_purchase_timestamp` | `str` | Timestamp when the customer placed the order. | 0 | 98,875 | Attribute / measure | Range: 2016-09-04 21:15:19 to 2018-10-17 17:30:18 |
| `olist_orders_dataset` | `order_approved_at` | `str` | Timestamp when payment was approved. | 160 | 90,733 | Attribute / measure | Range: 2016-09-15 12:16:38 to 2018-09-03 17:40:06; 0.16% null |
| `olist_orders_dataset` | `order_delivered_carrier_date` | `str` | Timestamp when the order was handed to the logistics carrier. | 1,783 | 81,018 | Attribute / measure | Range: 2016-10-08 10:34:01 to 2018-09-11 19:48:28; 1.79% null |
| `olist_orders_dataset` | `order_delivered_customer_date` | `str` | Timestamp of actual delivery to the customer. | 2,965 | 95,664 | Attribute / measure | Range: 2016-10-11 13:46:32 to 2018-10-17 13:22:46; 2.98% null |
| `olist_orders_dataset` | `order_estimated_delivery_date` | `str` | Estimated/promised delivery date communicated to the customer. | 0 | 459 | Attribute / measure | Range: 2016-09-30 00:00:00 to 2018-11-12 00:00:00 |

---

## `olist_products_dataset`

*Product catalog metadata including category name, text lengths, photo count, weight, and dimensions.*

- **Rows:** 32,951  |  **Columns:** 9  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_products_dataset` | `product_id` | `str` | Unique product identifier. | 0 | 32,951 | PK candidate (unique, non-null) | — |
| `olist_products_dataset` | `product_category_name` | `str` | Product category label in Portuguese. | 610 | 73 | Attribute / measure | 1.85% null |
| `olist_products_dataset` | `product_name_lenght` | `float64` | Character length of product name (note source spelling: 'lenght'). | 610 | 66 | Attribute / measure | Min=5.0, Med=51.0, Max=76.0; Source typo ('lenght'); 1.85% null |
| `olist_products_dataset` | `product_description_lenght` | `float64` | Character length of product description (note source spelling: 'lenght'). | 610 | 2,960 | Attribute / measure | Min=4.0, Med=595.0, Max=3992.0; Source typo ('lenght'); 1.85% null |
| `olist_products_dataset` | `product_photos_qty` | `float64` | Number of published product photos. | 610 | 19 | Attribute / measure | Min=1.0, Med=1.0, Max=20.0; 1.85% null |
| `olist_products_dataset` | `product_weight_g` | `float64` | Product weight in grams. | 2 | 2,204 | Attribute / measure | Min=0.0, Med=700.0, Max=40425.0; 0.01% null |
| `olist_products_dataset` | `product_length_cm` | `float64` | Product length in centimeters. | 2 | 99 | Attribute / measure | Min=7.0, Med=25.0, Max=105.0; 0.01% null |
| `olist_products_dataset` | `product_height_cm` | `float64` | Product height in centimeters. | 2 | 102 | Attribute / measure | Min=2.0, Med=13.0, Max=105.0; 0.01% null |
| `olist_products_dataset` | `product_width_cm` | `float64` | Product width in centimeters. | 2 | 95 | Attribute / measure | Min=6.0, Med=20.0, Max=118.0; 0.01% null |

---

## `olist_sellers_dataset`

*Seller records including identifier and zip code prefix, city, and state.*

- **Rows:** 3,095  |  **Columns:** 4  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `olist_sellers_dataset` | `seller_id` | `str` | Unique seller identifier. | 0 | 3,095 | PK candidate (unique, non-null) | — |
| `olist_sellers_dataset` | `seller_zip_code_prefix` | `int64` | First 5 digits of seller Brazilian postal code (CEP). | 0 | 2,246 | FK / non-unique ID | Has 1,027 leading-zero values — load as string |
| `olist_sellers_dataset` | `seller_city` | `str` | Seller city name. | 0 | 611 | Attribute / measure | — |
| `olist_sellers_dataset` | `seller_state` | `str` | Seller 2-letter Brazilian state code. | 0 | 23 | Attribute / measure | — |

---

## `product_category_name_translation`

*Lookup mapping Portuguese product category names to English equivalents.*

- **Rows:** 71  |  **Columns:** 2  |  **Exact Duplicate Rows:** 0

| Table Name | Column Name | Inferred Dtype | Description | Null Count | Unique Count | Candidate Key Status | Notes |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| `product_category_name_translation` | `product_category_name` | `str` | Product category label in Portuguese. | 0 | 71 | PK candidate (unique, non-null) | — |
| `product_category_name_translation` | `product_category_name_english` | `str` | Product category label translated into English. | 0 | 71 | PK candidate (unique, non-null) | — |
