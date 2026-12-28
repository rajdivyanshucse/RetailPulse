-- RetailPulse AI — Phase 4: Create Analytical & Foreign-Key Indexes
-- Safely rerunnable via IF NOT EXISTS.

CREATE INDEX IF NOT EXISTS idx_customers_unique_id
    ON analytics.customers (customer_unique_id);
CREATE INDEX IF NOT EXISTS idx_customers_zip_prefix
    ON analytics.customers (customer_zip_code_prefix);
CREATE INDEX IF NOT EXISTS idx_customers_state
    ON analytics.customers (customer_state);

CREATE INDEX IF NOT EXISTS idx_sellers_zip_prefix
    ON analytics.sellers (seller_zip_code_prefix);
CREATE INDEX IF NOT EXISTS idx_sellers_state
    ON analytics.sellers (seller_state);

CREATE INDEX IF NOT EXISTS idx_products_category_name
    ON analytics.products (product_category_name);

CREATE INDEX IF NOT EXISTS idx_geolocation_zip_prefix
    ON analytics.geolocation (geolocation_zip_code_prefix);

CREATE INDEX IF NOT EXISTS idx_orders_customer_id
    ON analytics.orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status
    ON analytics.orders (order_status);
CREATE INDEX IF NOT EXISTS idx_orders_purchase_timestamp
    ON analytics.orders (order_purchase_timestamp);

CREATE INDEX IF NOT EXISTS idx_order_items_product_id
    ON analytics.order_items (product_id);
CREATE INDEX IF NOT EXISTS idx_order_items_seller_id
    ON analytics.order_items (seller_id);

CREATE INDEX IF NOT EXISTS idx_order_payments_type
    ON analytics.order_payments (payment_type);

CREATE INDEX IF NOT EXISTS idx_order_reviews_order_id
    ON analytics.order_reviews (order_id);
CREATE INDEX IF NOT EXISTS idx_order_reviews_score
    ON analytics.order_reviews (review_score);
