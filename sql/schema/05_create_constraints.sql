-- RetailPulse AI — Phase 4: Primary Keys & Foreign Key Constraints
-- Idempotent blocks check pg_constraint before adding constraints.
--
-- Deliberate constraint omissions (documented from Phase 2/3 findings):
-- 1. analytics.geolocation has no PK (multiple coordinate points per ZIP prefix are expected).
-- 2. analytics.products.product_category_name has no FK to product_category_translation because
--    610 products are NULL and 13 products use 2 untranslated categories (pc_gamer,
--    portateis_cozinha_e_preparadores_de_alimentos).
-- 3. No FK from customers/sellers ZIP prefixes to geolocation (157 customer and 7 seller ZIPs
--    have no geolocation entry, and geolocation ZIPs are non-unique).
-- 4. Chronology inversions (1,382 orders) and payment_type='not_defined' (3 rows) are preserved
--    and flagged via boolean columns rather than rejected by CHECK constraints.

DO $$
BEGIN
    -- Primary Keys
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_product_category_translation') THEN
        ALTER TABLE analytics.product_category_translation
            ADD CONSTRAINT pk_product_category_translation PRIMARY KEY (product_category_name);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_customers') THEN
        ALTER TABLE analytics.customers
            ADD CONSTRAINT pk_customers PRIMARY KEY (customer_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_sellers') THEN
        ALTER TABLE analytics.sellers
            ADD CONSTRAINT pk_sellers PRIMARY KEY (seller_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_products') THEN
        ALTER TABLE analytics.products
            ADD CONSTRAINT pk_products PRIMARY KEY (product_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_orders') THEN
        ALTER TABLE analytics.orders
            ADD CONSTRAINT pk_orders PRIMARY KEY (order_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_order_items') THEN
        ALTER TABLE analytics.order_items
            ADD CONSTRAINT pk_order_items PRIMARY KEY (order_id, order_item_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_order_payments') THEN
        ALTER TABLE analytics.order_payments
            ADD CONSTRAINT pk_order_payments PRIMARY KEY (order_id, payment_sequential);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_order_reviews') THEN
        ALTER TABLE analytics.order_reviews
            ADD CONSTRAINT pk_order_reviews PRIMARY KEY (review_id, order_id);
    END IF;

    -- Foreign Keys
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_orders_customer') THEN
        ALTER TABLE analytics.orders
            ADD CONSTRAINT fk_orders_customer
            FOREIGN KEY (customer_id) REFERENCES analytics.customers (customer_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_order_items_order') THEN
        ALTER TABLE analytics.order_items
            ADD CONSTRAINT fk_order_items_order
            FOREIGN KEY (order_id) REFERENCES analytics.orders (order_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_order_items_product') THEN
        ALTER TABLE analytics.order_items
            ADD CONSTRAINT fk_order_items_product
            FOREIGN KEY (product_id) REFERENCES analytics.products (product_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_order_items_seller') THEN
        ALTER TABLE analytics.order_items
            ADD CONSTRAINT fk_order_items_seller
            FOREIGN KEY (seller_id) REFERENCES analytics.sellers (seller_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_order_payments_order') THEN
        ALTER TABLE analytics.order_payments
            ADD CONSTRAINT fk_order_payments_order
            FOREIGN KEY (order_id) REFERENCES analytics.orders (order_id);
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_order_reviews_order') THEN
        ALTER TABLE analytics.order_reviews
            ADD CONSTRAINT fk_order_reviews_order
            FOREIGN KEY (order_id) REFERENCES analytics.orders (order_id);
    END IF;
END $$;
