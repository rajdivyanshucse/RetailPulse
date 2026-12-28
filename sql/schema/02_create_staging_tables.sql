-- RetailPulse AI — Phase 4: Create Staging Tables
-- 1:1 representation of the 9 Phase 3 cleaned CSV files in data/processed/.
-- Constraints are deferred to analytics.* so staging preserves exact CSV payloads for auditing.

CREATE TABLE IF NOT EXISTS staging.product_category_translation (
    product_category_name         VARCHAR(100),
    product_category_name_english VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS staging.customers (
    customer_id              VARCHAR(64),
    customer_unique_id       VARCHAR(64),
    customer_zip_code_prefix VARCHAR(5),
    customer_city            VARCHAR(120),
    customer_state           CHAR(2)
);

CREATE TABLE IF NOT EXISTS staging.sellers (
    seller_id              VARCHAR(64),
    seller_zip_code_prefix VARCHAR(5),
    seller_city            VARCHAR(120),
    seller_state           CHAR(2)
);

CREATE TABLE IF NOT EXISTS staging.products (
    product_id                 VARCHAR(64),
    product_category_name      VARCHAR(100),
    product_name_lenght        INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty         INTEGER,
    product_weight_g           INTEGER,
    product_length_cm          INTEGER,
    product_height_cm          INTEGER,
    product_width_cm           INTEGER,
    flag_category_missing      BOOLEAN,
    flag_category_untranslated BOOLEAN,
    flag_weight_le_zero        BOOLEAN
);

CREATE TABLE IF NOT EXISTS staging.geolocation (
    geolocation_zip_code_prefix VARCHAR(5),
    geolocation_lat             DOUBLE PRECISION,
    geolocation_lng             DOUBLE PRECISION,
    geolocation_city            VARCHAR(120),
    geolocation_state           CHAR(2),
    geolocation_city_normalized VARCHAR(120),
    flag_outside_brazil_bounds  BOOLEAN
);

CREATE TABLE IF NOT EXISTS staging.orders (
    order_id                        VARCHAR(64),
    customer_id                     VARCHAR(64),
    order_status                    VARCHAR(32),
    order_purchase_timestamp        TIMESTAMP WITHOUT TIME ZONE,
    order_approved_at               TIMESTAMP WITHOUT TIME ZONE,
    order_delivered_carrier_date    TIMESTAMP WITHOUT TIME ZONE,
    order_delivered_customer_date   TIMESTAMP WITHOUT TIME ZONE,
    order_estimated_delivery_date   TIMESTAMP WITHOUT TIME ZONE,
    flag_approved_before_purchase   BOOLEAN,
    flag_carrier_before_approved    BOOLEAN,
    flag_carrier_before_purchase    BOOLEAN,
    flag_delivered_before_carrier   BOOLEAN,
    flag_delivered_before_purchase  BOOLEAN,
    flag_has_chronology_issue       BOOLEAN,
    flag_delivered_missing_timestamp BOOLEAN
);

CREATE TABLE IF NOT EXISTS staging.order_items (
    order_id             VARCHAR(64),
    order_item_id        VARCHAR(16),
    product_id           VARCHAR(64),
    seller_id            VARCHAR(64),
    shipping_limit_date  TIMESTAMP WITHOUT TIME ZONE,
    price                NUMERIC(12, 2),
    freight_value        NUMERIC(12, 2),
    flag_price_le_zero   BOOLEAN,
    flag_freight_negative BOOLEAN,
    flag_freight_zero    BOOLEAN
);

CREATE TABLE IF NOT EXISTS staging.order_payments (
    order_id                      VARCHAR(64),
    payment_sequential            INTEGER,
    payment_type                  VARCHAR(32),
    payment_installments          INTEGER,
    payment_value                 NUMERIC(12, 2),
    flag_payment_value_le_zero    BOOLEAN,
    flag_installments_zero        BOOLEAN,
    flag_payment_type_not_defined BOOLEAN,
    flag_high_installments        BOOLEAN
);

CREATE TABLE IF NOT EXISTS staging.order_reviews (
    review_id                 VARCHAR(64),
    order_id                  VARCHAR(64),
    review_score              SMALLINT,
    review_comment_title      TEXT,
    review_comment_message    TEXT,
    review_creation_date      TIMESTAMP WITHOUT TIME ZONE,
    review_answer_timestamp   TIMESTAMP WITHOUT TIME ZONE,
    flag_answer_before_creation BOOLEAN,
    flag_invalid_review_score BOOLEAN,
    flag_has_comment_title    BOOLEAN,
    flag_has_comment_message  BOOLEAN
);
