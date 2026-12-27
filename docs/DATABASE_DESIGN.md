# Database Design (Initial Draft) — RetailPulse AI

> [!IMPORTANT]
> **Verification Status: UNVERIFIED DRAFT**  
> This relational database design is based on the expected structure of the official [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). **The CSV files have not yet been downloaded, profiled, or validated locally.** Actual column names, data types, nullability, uniqueness constraints, and referential integrity must be verified in Phase 2 and Phase 3 before executing DDL scripts.

---

## 1. Layered Database Architecture

PostgreSQL will be organized into three logical schemas to separate raw loading from business logic:

| Schema | Purpose | Mutability |
| --- | --- | --- |
| `raw` | Near-1:1 landing tables mirroring source CSV columns (loaded as-is or minimally typed for auditing) | Replaced/reloaded per run |
| `staging` | Cleaned, standardized, typed, and deduplicated relational tables with enforced constraints | Rebuilt by Python/SQL ETL |
| `analytics` | Analytics-ready views and star-schema fact/dimension views powering SQL reports, Excel, and Power BI | Views / materialized views |

---

## 2. Expected Source Entities & Attributes (Relational Layer)

### 2.1 `customers` (`olist_customers_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `customer_id` | `VARCHAR` | **PK** | Order-scoped customer identifier in Olist (expected unique per order, **not** per person) |
| `customer_unique_id` | `VARCHAR` | Indexed | Person/account-level identifier required for repeat-purchase and cohort retention analysis |
| `customer_zip_code_prefix` | `VARCHAR(5)` | Logical FK | Preserved as text to retain leading zeros; links to aggregated geolocation |
| `customer_city` | `VARCHAR` | Attribute | Customer city name (check casing/accents during profiling) |
| `customer_state` | `CHAR(2)` | Attribute | Brazilian 2-letter state code |

### 2.2 `orders` (`olist_orders_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `order_id` | `VARCHAR` | **PK** | Unique order header identifier |
| `customer_id` | `VARCHAR` | **FK** → `customers.customer_id` | Links order to customer record |
| `order_status` | `VARCHAR` | Attribute | Expected values such as `delivered`, `shipped`, `canceled`, `unavailable`, etc. |
| `order_purchase_timestamp` | `TIMESTAMP` | Timestamp | When the customer placed the order |
| `order_approved_at` | `TIMESTAMP` | Timestamp (nullable) | Payment approval timestamp |
| `order_delivered_carrier_date` | `TIMESTAMP` | Timestamp (nullable) | Handoff to logistics carrier |
| `order_delivered_customer_date` | `TIMESTAMP` | Timestamp (nullable) | Actual delivery timestamp to customer |
| `order_estimated_delivery_date` | `TIMESTAMP` | Timestamp | Promised/estimated delivery date |

### 2.3 `order_items` (`olist_order_items_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `order_id` | `VARCHAR` | **PK (Composite)**, **FK** → `orders.order_id` | Order header reference |
| `order_item_id` | `INTEGER` | **PK (Composite)** | Sequential line item number within an order |
| `product_id` | `VARCHAR` | **FK** → `products.product_id` | Product purchased |
| `seller_id` | `VARCHAR` | **FK** → `sellers.seller_id` | Fulfilling seller |
| `shipping_limit_date` | `TIMESTAMP` | Timestamp | Seller shipping deadline for carrier handoff |
| `price` | `NUMERIC(12,2)` | Measure | Unit item price excluding freight |
| `freight_value` | `NUMERIC(12,2)` | Measure | Item-allocated freight/shipping charge |

### 2.4 `order_payments` (`olist_order_payments_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `order_id` | `VARCHAR` | **PK (Composite)**, **FK** → `orders.order_id` | Order header reference |
| `payment_sequential` | `INTEGER` | **PK (Composite)** | Sequence index for orders paid using multiple methods/vouchers |
| `payment_type` | `VARCHAR` | Attribute | Expected types such as credit card, boleto, voucher, debit card |
| `payment_installments` | `INTEGER` | Measure | Number of chosen installments |
| `payment_value` | `NUMERIC(12,2)` | Measure | Transaction amount paid for this payment record |

### 2.5 `order_reviews` (`olist_order_reviews_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `review_id` | `VARCHAR` | **PK (Composite candidate)** | Verify uniqueness in Phase 2 — may repeat across multiple orders |
| `order_id` | `VARCHAR` | **PK (Composite candidate)**, **FK** → `orders.order_id` | Order reviewed |
| `review_score` | `SMALLINT` | Measure | Expected integer rating `1` to `5` |
| `review_comment_title` | `TEXT` | Attribute (nullable) | Optional short title |
| `review_comment_message` | `TEXT` | Attribute (nullable) | Optional free-text comment |
| `review_creation_date` | `TIMESTAMP` | Timestamp | Survey sent/created timestamp |
| `review_answer_timestamp` | `TIMESTAMP` | Timestamp | Customer response timestamp |

### 2.6 `products` (`olist_products_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `product_id` | `VARCHAR` | **PK** | Unique product identifier |
| `product_category_name` | `VARCHAR` | Logical FK (nullable) → `product_category_translation` | Portuguese category name; nullable values expected |
| `product_name_lenght` | `INTEGER` | Attribute (nullable) | Verify exact spelling (`lenght` typo is known in public schema docs) |
| `product_description_lenght` | `INTEGER` | Attribute (nullable) | Verify exact spelling (`lenght` vs `length`) |
| `product_photos_qty` | `INTEGER` | Attribute (nullable) | Number of published photos |
| `product_weight_g` | `INTEGER` | Attribute (nullable) | Product weight in grams |
| `product_length_cm` | `INTEGER` | Attribute (nullable) | Length in centimeters |
| `product_height_cm` | `INTEGER` | Attribute (nullable) | Height in centimeters |
| `product_width_cm` | `INTEGER` | Attribute (nullable) | Width in centimeters |

### 2.7 `sellers` (`olist_sellers_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `seller_id` | `VARCHAR` | **PK** | Unique seller identifier |
| `seller_zip_code_prefix` | `VARCHAR(5)` | Logical FK | Preserved as text to retain leading zeros |
| `seller_city` | `VARCHAR` | Attribute | Seller city name |
| `seller_state` | `CHAR(2)` | Attribute | Brazilian 2-letter state code |

### 2.8 `geolocation` (`olist_geolocation_dataset.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `geolocation_zip_code_prefix` | `VARCHAR(5)` | Non-unique Key | Expected **many rows per zip code prefix** (risk of join fan-out if joined raw!) |
| `geolocation_lat` | `NUMERIC(10,6)` | Measure | Latitude coordinate |
| `geolocation_lng` | `NUMERIC(10,6)` | Measure | Longitude coordinate |
| `geolocation_city` | `VARCHAR` | Attribute | City name (may contain diacritic/spelling variants) |
| `geolocation_state` | `CHAR(2)` | Attribute | State code |

### 2.9 `product_category_translation` (`product_category_name_translation.csv`)
| Column (Expected) | Expected Type | Key / Role | Notes |
| --- | --- | --- | --- |
| `product_category_name` | `VARCHAR` | **PK** | Portuguese category name |
| `product_category_name_english` | `VARCHAR` | Attribute | English category translation |

---

## 3. Conceptual Entity-Relationship Diagram (Unverified)

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ ORDER_PAYMENTS : paid_by
    ORDERS ||--o{ ORDER_REVIEWS : receives
    PRODUCTS ||--o{ ORDER_ITEMS : included_in
    SELLERS ||--o{ ORDER_ITEMS : fulfills
    PRODUCT_CATEGORY_TRANSLATION |o--o{ PRODUCTS : translates
    GEOLOCATION_SUMMARY |o--o{ CUSTOMERS : locates
    GEOLOCATION_SUMMARY |o--o{ SELLERS : locates

    CUSTOMERS {
        varchar customer_id PK
        varchar customer_unique_id
        varchar customer_zip_code_prefix
        varchar customer_city
        char customer_state
    }
    ORDERS {
        varchar order_id PK
        varchar customer_id FK
        varchar order_status
        timestamp order_purchase_timestamp
        timestamp order_approved_at
        timestamp order_delivered_carrier_date
        timestamp order_delivered_customer_date
        timestamp order_estimated_delivery_date
    }
    ORDER_ITEMS {
        varchar order_id PK, FK
        int order_item_id PK
        varchar product_id FK
        varchar seller_id FK
        timestamp shipping_limit_date
        numeric price
        numeric freight_value
    }
    ORDER_PAYMENTS {
        varchar order_id PK, FK
        int payment_sequential PK
        varchar payment_type
        int payment_installments
        numeric payment_value
    }
    ORDER_REVIEWS {
        varchar review_id PK
        varchar order_id PK, FK
        smallint review_score
        timestamp review_creation_date
        timestamp review_answer_timestamp
    }
    PRODUCTS {
        varchar product_id PK
        varchar product_category_name FK
        int product_weight_g
    }
    SELLERS {
        varchar seller_id PK
        varchar seller_zip_code_prefix
        varchar seller_city
        char seller_state
    }
    PRODUCT_CATEGORY_TRANSLATION {
        varchar product_category_name PK
        varchar product_category_name_english
    }
    GEOLOCATION_SUMMARY {
        varchar zip_code_prefix PK
        numeric avg_lat
        numeric avg_lng
        varchar canonical_city
        char state
    }
```

---

## 4. Key Modeling Risks to Verify in Phase 2 & Phase 3

1. **Join Fan-Out Prevention:** Never join `order_items`, `order_payments`, and `order_reviews` directly in a single flat SQL query before aggregating to `order_id` grain. Each table has a different 1-to-many cardinality per order.
2. **Geolocation Deduplication:** Raw `olist_geolocation_dataset.csv` is expected to contain multiple coordinate rows per zip prefix. Aggregate into `geolocation_summary` (1 row per `zip_code_prefix`, e.g., median/mean coordinates and standardized city/state) prior to joining to `customers` or `sellers`.
3. **Zip Code Leading Zeros:** Read zip code prefixes explicitly as strings (`dtype=str`), never integers, to preserve 5-digit Brazilian CEP prefixes.
4. **Customer Identifier Semantics:** Always use `customer_unique_id` (not `customer_id`) for unique customer counts, repeat purchase rates, RFM scoring, and cohort retention.
5. **Review Key Uniqueness:** Verify whether `(review_id, order_id)` is strictly unique and whether an order can have multiple reviews.
6. **Product Category Coverage:** Check for products with `NULL` category names or Portuguese categories absent from `product_category_name_translation.csv`, and confirm exact column spelling (`lenght` vs `length`).
7. **Orphan Keys & Timestamp Order:** Check for orphan FKs across tables and verify chronological consistency (`purchase <= approved <= delivered_carrier <= delivered_customer`).

---

## 5. Planned Analytical Star Schema (For Power BI & SQL Reporting)

In Phases 5–6, `staging` tables will expose analytics-ready views designed for BI consumption:

- **Fact Tables / Views:**
  - `fact_orders` (grain: 1 row per `order_id` — order dates, status, delivery SLA metrics, aggregated item total, freight total, payment total, review summary)
  - `fact_order_items` (grain: 1 row per `order_id`, `order_item_id` — product/seller/category revenue analysis)
  - `fact_payments` (grain: 1 row per `order_id`, `payment_sequential` — payment method and installment analysis)
- **Dimension Tables / Views:**
  - `dim_date` (generated calendar spine with year, quarter, month, week, day-of-week flags)
  - `dim_customers` (deduplicated/mapped with `customer_unique_id` and location attributes)
  - `dim_products` (with English category fallback `"Unknown"` where missing)
  - `dim_sellers` (with canonical geolocation attributes)
  - `dim_geolocation` (1 row per 5-digit `zip_code_prefix`)
