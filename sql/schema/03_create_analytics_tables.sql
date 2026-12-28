-- RetailPulse AI — Phase 4: Create Analytics Relational Tables
-- Typed, constrained relational layer preserving Phase 3 flags, leading-zero CEPs,
-- naive local timestamps, and verified composite/1:N keys.

CREATE TABLE IF NOT EXISTS analytics.product_category_translation (
    product_category_name         VARCHAR(100) NOT NULL,
    product_category_name_english VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.customers (
    customer_id              VARCHAR(64) NOT NULL,
    customer_unique_id       VARCHAR(64) NOT NULL,
    customer_zip_code_prefix VARCHAR(5)  NOT NULL,
    customer_city            VARCHAR(120) NOT NULL,
    customer_state           CHAR(2)     NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.sellers (
    seller_id              VARCHAR(64) NOT NULL,
    seller_zip_code_prefix VARCHAR(5)  NOT NULL,
    seller_city            VARCHAR(120) NOT NULL,
    seller_state           CHAR(2)     NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.products (
    product_id                 VARCHAR(64) NOT NULL,
    product_category_name      VARCHAR(100),
    product_name_lenght        INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty         INTEGER,
    product_weight_g           INTEGER,
    product_length_cm          INTEGER,
    product_height_cm          INTEGER,
    product_width_cm           INTEGER,
    flag_category_missing      BOOLEAN NOT NULL,
    flag_category_untranslated BOOLEAN NOT NULL,
    flag_weight_le_zero        BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.geolocation (
    geolocation_zip_code_prefix VARCHAR(5)       NOT NULL,
    geolocation_lat             DOUBLE PRECISION NOT NULL,
    geolocation_lng             DOUBLE PRECISION NOT NULL,
    geolocation_city            VARCHAR(120)     NOT NULL,
    geolocation_state           CHAR(2)          NOT NULL,
    geolocation_city_normalized VARCHAR(120)     NOT NULL,
    flag_outside_brazil_bounds  BOOLEAN          NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.orders (
    order_id                         VARCHAR(64) NOT NULL,
    customer_id                      VARCHAR(64) NOT NULL,
    order_status                     VARCHAR(32) NOT NULL,
    order_purchase_timestamp         TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    order_approved_at                TIMESTAMP WITHOUT TIME ZONE,
    order_delivered_carrier_date     TIMESTAMP WITHOUT TIME ZONE,
    order_delivered_customer_date    TIMESTAMP WITHOUT TIME ZONE,
    order_estimated_delivery_date    TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    flag_approved_before_purchase    BOOLEAN NOT NULL,
    flag_carrier_before_approved     BOOLEAN NOT NULL,
    flag_carrier_before_purchase     BOOLEAN NOT NULL,
    flag_delivered_before_carrier    BOOLEAN NOT NULL,
    flag_delivered_before_purchase   BOOLEAN NOT NULL,
    flag_has_chronology_issue        BOOLEAN NOT NULL,
    flag_delivered_missing_timestamp BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.order_items (
    order_id              VARCHAR(64)    NOT NULL,
    order_item_id         VARCHAR(16)    NOT NULL,
    product_id            VARCHAR(64)    NOT NULL,
    seller_id             VARCHAR(64)    NOT NULL,
    shipping_limit_date   TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    price                 NUMERIC(12, 2) NOT NULL,
    freight_value         NUMERIC(12, 2) NOT NULL,
    flag_price_le_zero    BOOLEAN        NOT NULL,
    flag_freight_negative BOOLEAN        NOT NULL,
    flag_freight_zero     BOOLEAN        NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.order_payments (
    order_id                      VARCHAR(64)    NOT NULL,
    payment_sequential            INTEGER        NOT NULL,
    payment_type                  VARCHAR(32)    NOT NULL,
    payment_installments          INTEGER        NOT NULL,
    payment_value                 NUMERIC(12, 2) NOT NULL,
    flag_payment_value_le_zero    BOOLEAN        NOT NULL,
    flag_installments_zero        BOOLEAN        NOT NULL,
    flag_payment_type_not_defined BOOLEAN        NOT NULL,
    flag_high_installments        BOOLEAN        NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.order_reviews (
    review_id                   VARCHAR(64) NOT NULL,
    order_id                    VARCHAR(64) NOT NULL,
    review_score                SMALLINT    NOT NULL,
    review_comment_title        TEXT,
    review_comment_message      TEXT,
    review_creation_date        TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    review_answer_timestamp     TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    flag_answer_before_creation BOOLEAN     NOT NULL,
    flag_invalid_review_score   BOOLEAN     NOT NULL,
    flag_has_comment_title      BOOLEAN     NOT NULL,
    flag_has_comment_message    BOOLEAN     NOT NULL
);
