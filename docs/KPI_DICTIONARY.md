# KPI Dictionary (Initial Baseline) — RetailPulse AI

**Purpose:** Establish unambiguous, auditable KPI definitions before writing ETL logic, SQL views, or Power BI DAX measures.

> **Status:** Initial baseline definitions (Phase 1). Final edge-case rules (e.g., exact order statuses included, handling of missing delivery timestamps, and reconciliation tolerances) will be confirmed after Phase 2 data profiling.

---

## 1. Critical Financial Metric Distinctions

In the Olist dataset, **payment value**, **item price**, **freight**, and **revenue** are **NOT interchangeable**. Mixing them causes double-counting or misleading totals.

| Concept | Source Field(s) | Grain | What It Represents | Key Caution |
| --- | --- | --- | --- | --- |
| **Item Price (Product Sales / Merchandise Value)** | `order_items.price` | Order line item | Sale price of the physical product excluding shipping/freight | Excludes shipping; must be aggregated to `order_id` before joining to payments |
| **Freight Value (Shipping Revenue / Cost)** | `order_items.freight_value` | Order line item | Shipping charge allocated to a line item | Not product margin; keep separate from item price |
| **Order Gross Value (Items + Freight)** | `SUM(price + freight_value)` | Order | Total billed merchandise + shipping value from order items | Compare against `order_payments.payment_value` to detect discrepancies/vouchers/rounding |
| **Order Payment Value (Gross Cash / Tendered)** | `SUM(order_payments.payment_value)` | Order (across `payment_sequential`) | Total value settled across payment instruments (credit card, boleto, voucher, debit card) | Can include vouchers/interest/adjustments; may differ from `SUM(price + freight_value)` and may include non-delivered orders if unfiltered |
| **Recognized Net Product Revenue (Primary Revenue KPI)** | `SUM(order_items.price)` filtered to eligible orders | Order line item / Order | Product revenue from completed/valid orders (default candidate: `order_status = 'delivered'`) | Explicitly label status filter; report freight separately and compare against Gross Payment Value in reconciliation |

> **Governance Rule:** Every revenue chart or table in RetailPulse AI must explicitly state:
> 1. Which financial basis it uses (`item_price`, `item_price + freight`, or `payment_value`).
> 2. Which `order_status` filter is applied (default analytical baseline: `delivered` orders; full-funnel counts reported separately).
> 3. Which timestamp anchors the period (default: `order_purchase_timestamp`).

---

## 2. Core KPI Definitions

### KPI-01: Total Revenue
- **Business Question:** How much recognized merchandise revenue did the business generate in the selected period?
- **Formula (Default Baseline):**
  $$\text{Total Revenue} = \sum \text{order\_items.price} \quad (\text{where } \text{order\_status} = \text{'delivered'})$$
- **Complementary Metrics (Always Reported Separately):**
  - `Total Freight Value` = `SUM(order_items.freight_value)` (delivered orders)
  - `Total Gross Order Value (Items + Freight)` = `SUM(order_items.price + order_items.freight_value)` (delivered orders)
  - `Total Payment Value` = `SUM(order_payments.payment_value)` (report both all-orders and delivered-only for reconciliation)
- **Required Fields:** `orders.order_id`, `orders.order_status`, `orders.order_purchase_timestamp`, `order_items.price`, `order_items.freight_value`
- **Assumptions & Caveats:** Taxes, discounts outside vouchers, returns/refunds, and seller commissions are not separately represented in Olist; therefore this KPI reflects marketplace gross merchandise sales (excluding freight) on delivered orders, not GAAP net accounting revenue. Verify any `delivered` orders missing `order_items` records in Phase 2.

---

### KPI-02: Total Orders
- **Business Question:** How many distinct orders were placed (or delivered) in the selected period?
- **Formula:**
  $$\text{Total Orders} = \text{COUNT(DISTINCT orders.order\_id)}$$
- **Variants:**
  - `Placed Orders`: All statuses (shows top-of-funnel demand).
  - `Delivered Orders`: Filtered to `order_status = 'delivered'` (default denominator for revenue AOV and delivery KPIs).
  - `Canceled / Unavailable Rate`: Orders with `canceled` or `unavailable` status ÷ `Placed Orders`.
- **Required Fields:** `orders.order_id`, `orders.order_status`, `orders.order_purchase_timestamp`
- **Assumptions & Caveats:** Always compute from `orders` (1 row per order) or using `COUNT(DISTINCT order_id)` to avoid inflation from line-item or payment joins.

---

### KPI-03: Average Order Value (AOV)
- **Business Question:** What is the average revenue value of a completed order?
- **Formula (Primary — Item Revenue Basis):**
  $$\text{AOV} = \frac{\text{Total Revenue (Delivered Item Price)}}{\text{Delivered Orders with Items}}$$
- **Variant (Customer Spend Basis — Clearly Labeled):**
  $$\text{AOV}_{\text{Gross}} = \frac{\sum (\text{price} + \text{freight\_value})}{\text{Delivered Orders with Items}}$$
  $$\text{AOV}_{\text{Payment}} = \frac{\sum \text{payment\_value}}{\text{Delivered Orders with Payments}}$$
- **Required Fields:** `orders.order_id`, `orders.order_status`, `order_items.price`, `order_items.freight_value`, `order_payments.payment_value`
- **Assumptions & Caveats:** Use matching numerator and denominator populations (orders that have corresponding items/payments). Also inspect median order value alongside mean AOV if extreme outliers appear in Phase 2 profiling.

---

### KPI-04: Monthly Revenue
- **Business Question:** How much recognized revenue is generated each calendar month?
- **Formula:**
  $$\text{Monthly Revenue}_m = \sum_{i \in m} \text{order\_items.price} \quad (\text{where } \text{order\_status} = \text{'delivered'})$$
- **Period Grouping:** `DATE_TRUNC('month', orders.order_purchase_timestamp)`
- **Required Fields:** `orders.order_id`, `orders.order_status`, `orders.order_purchase_timestamp`, `order_items.price`
- **Assumptions & Caveats:** Flag partial first/last months in the dataset during Phase 2 profiling so incomplete boundary months are not misinterpreted as sharp growth or decline.

---

### KPI-05: Revenue Growth (MoM & YoY)
- **Business Question:** How fast is revenue growing or contracting relative to the prior period?
- **Formulas:**
  $$\text{MoM Growth \%}_m = \frac{\text{Monthly Revenue}_m - \text{Monthly Revenue}_{m-1}}{\text{Monthly Revenue}_{m-1}} \times 100$$
  $$\text{YoY Growth \%}_m = \frac{\text{Monthly Revenue}_m - \text{Monthly Revenue}_{m-12}}{\text{Monthly Revenue}_{m-12}} \times 100$$
- **Required Fields:** Derived from `KPI-04: Monthly Revenue` + `dim_date` calendar spine
- **Assumptions & Caveats:** Return `NULL` (not `0%` or infinity) when the prior-period denominator is zero or missing. Exclude partial boundary months from headline growth commentary.

---

### KPI-06: Repeat Customer Rate
- **Business Question:** What percentage of unique customers placed more than one order?
- **Formula:**
  $$\text{Repeat Customer Rate \%} = \frac{\text{COUNT(DISTINCT } c \text{ with } \ge 2 \text{ qualifying orders)}}{\text{COUNT(DISTINCT } c \text{ with } \ge 1 \text{ qualifying order)}} \times 100$$
  where $c$ = `customers.customer_unique_id`.
- **Required Fields:** `customers.customer_id`, `customers.customer_unique_id`, `orders.order_id`, `orders.order_status`
- **Assumptions & Caveats:** **Never** use `customer_id` here (expected to be order-scoped in Olist). Specify whether qualifying orders mean `delivered` only or all non-canceled orders; verify multi-item single orders are counted as **1** order (not multiple orders).

---

### KPI-07: Customer Retention (Cohort Retention Rate)
- **Business Question:** Of customers acquired in month $t_0$, what percentage return to place another order in subsequent month $t_0 + k$?
- **Formula:**
  $$\text{Cohort Retention \%}(t_0, k) = \frac{\text{Active Unique Customers from Cohort } t_0 \text{ in Month } t_0 + k}{\text{Total Unique Customers Acquired in Cohort } t_0} \times 100$$
  where:
  - Acquisition cohort $t_0$ = `DATE_TRUNC('month', MIN(order_purchase_timestamp))` per `customer_unique_id`.
  - Month offset $k$ = whole calendar months elapsed since $t_0$ ($k = 0 \Rightarrow 100\%$).
- **Required Fields:** `customers.customer_unique_id`, `customers.customer_id`, `orders.order_id`, `orders.order_status`, `orders.order_purchase_timestamp`
- **Assumptions & Caveats:** Apply consistent order status filtering to both acquisition and repeat activity. Note right-censoring for recent cohorts that have fewer observed months $k$.

---

### KPI-08: Average Delivery Time
- **Business Question:** How many days, on average, does it take from order placement to customer delivery?
- **Formula:**
  $$\text{Average Delivery Time (days)} = \text{AVG}\left(\frac{\text{order\_delivered\_customer\_date} - \text{order\_purchase\_timestamp}}{86400\text{ seconds}}\right)$$
- **Operational Sub-Metrics:**
  - `Approval Time` = `order_approved_at - order_purchase_timestamp`
  - `Seller Handling Time` = `order_delivered_carrier_date - order_approved_at`
  - `Carrier Transit Time` = `order_delivered_customer_date - order_delivered_carrier_date`
- **Required Fields:** `orders.order_status`, `orders.order_purchase_timestamp`, `orders.order_approved_at`, `orders.order_delivered_carrier_date`, `orders.order_delivered_customer_date`
- **Assumptions & Caveats:** Filter to `order_status = 'delivered'` with non-null, logically ordered timestamps (`delivered_customer_date >= purchase_timestamp`). Report median and P90 delivery days alongside mean to guard against long-tail shipping skew.

---

### KPI-09: Delivery Delay Rate
- **Business Question:** What share of delivered orders arrived later than the promised estimated delivery date?
- **Formula:**
  $$\text{Delivery Delay Rate \%} = \frac{\text{COUNT(orders where } \text{actual\_date} > \text{estimated\_date)}}{\text{COUNT(delivered orders with both timestamps present)}} \times 100$$
  *(Exact date-vs-timestamp comparison — e.g., comparing calendar dates `DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)` vs. raw timestamps — will be standardized in Phase 3 after inspecting timestamp granularity.)*
- **Complementary Metric:** `Average Days Late (Delayed Orders Only)`.
- **Required Fields:** `orders.order_id`, `orders.order_status`, `orders.order_delivered_customer_date`, `orders.order_estimated_delivery_date`
- **Assumptions & Caveats:** Document whether `order_estimated_delivery_date` is stored as midnight `00:00:00` (if so, comparing raw timestamps can falsely mark same-day deliveries as late; casting to `DATE` prevents that artifact).

---

### KPI-10: Product Category Contribution
- **Business Question:** What share of total merchandise revenue (and units sold) does each product category contribute?
- **Formula:**
  $$\text{Category Revenue Share \%}_g = \frac{\sum_{i \in g} \text{order\_items.price}}{\sum_{\text{all } i} \text{order\_items.price}} \times 100 \quad (\text{where } \text{order\_status} = \text{'delivered'})$$
- **Complementary Metric:** `Category Order Share %` (`COUNT(DISTINCT order_id)` per category) and `Category Freight Ratio` (`SUM(freight_value) / SUM(price)`).
- **Required Fields:** `order_items.order_id`, `order_items.product_id`, `order_items.price`, `order_items.freight_value`, `products.product_category_name`, `product_category_name_translation.product_category_name_english`, `orders.order_status`
- **Assumptions & Caveats:** Group missing category names or missing English translations explicitly as `'Unknown / Uncategorized'` so category shares sum to exactly `100%`. Note that multi-category orders contribute to each category's order count, so `Category Order Share %` can sum above `100%` (unlike revenue share).

---

### KPI-11: Review Score Distribution
- **Business Question:** How are customer ratings distributed across 1-star to 5-star scores?
- **Formula:**
  $$\text{Review Score Share \%}_s = \frac{\text{COUNT(reviews with } \text{review\_score} = s)}{\text{COUNT(total valid reviews)}} \times 100 \quad \text{for } s \in \{1, 2, 3, 4, 5\}$$
- **Complementary Metrics:**
  - `Average Review Score` = `AVG(review_score)`
  - `Low-Score Rate (1–2 Stars %)` and `Top-Score Rate (5 Stars %)`
- **Required Fields:** `order_reviews.review_id`, `order_reviews.order_id`, `order_reviews.review_score`, `orders.order_status`
- **Assumptions & Caveats:** Confirm in Phase 2 whether orders can have multiple reviews or if a single `review_id` spans multiple orders. Specify clearly whether metrics are computed at **review grain** or deduplicated **order grain** (e.g., latest review per order). Do not join `order_reviews` directly to `order_items` before aggregating, as that multiplies review counts by basket size.
