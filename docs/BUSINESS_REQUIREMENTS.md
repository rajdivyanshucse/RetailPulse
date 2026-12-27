# Business Requirements — RetailPulse AI

**Document Purpose:** Define the business problems, stakeholder requirements, and analytical questions that RetailPulse AI must answer once the Olist dataset is acquired and validated.

> **Status:** Initial baseline requirements (Phase 1). No analytical conclusions or dataset statistics exist yet.

---

## 1. Core Business Problems

1. **Fragmented Sales Visibility:** Revenue, item pricing, freight charges, and payment records exist in separate relational tables, risking double-counting or inconsistent definitions across reports.
2. **Product & Category Concentration:** Decision-makers need clarity on which categories drive sales volume vs. revenue value, and where long-tail or low-performing assortments sit.
3. **Opaque Customer Loyalty:** Without reconciling order-scoped identifiers to unique customer accounts, repeat purchase behavior and customer retention cannot be reliably measured.
4. **Regional Imbalance:** Brazil spans distinct economic and geographic regions; stakeholders need to understand demand concentration, seller distribution, and cross-state fulfillment friction.
5. **Delivery SLA & Satisfaction Risk:** Late deliveries erode customer trust and marketplace ratings. Operations teams need evidence on where delays happen and how strongly they correlate with review scores.
6. **Payment Behavior & Friction:** Installment financing and multiple payment types shape conversion and cash flow, requiring clear breakdowns of customer payment preferences.

---

## 2. Analytical Questions by Domain

### A. Sales & Revenue Performance
- How do total revenue, order volume, and average order value (AOV) evolve monthly and quarterly?
- What is the month-over-month (MoM) and year-over-year (YoY) revenue growth rate where overlapping periods exist?
- How much of total customer payment value comes from product item prices versus freight charges?
- What share of orders fall into each order status (`delivered`, `shipped`, `canceled`, `unavailable`, etc.), and how does excluding non-completed orders affect headline KPIs?
- Are there recurring seasonal patterns, day-of-week trends, or peak purchase hours?

### B. Product & Category Performance
- Which product categories contribute the largest share of item revenue and units sold?
- Which categories have high average item price versus high order volume?
- How do freight-to-price ratios vary across categories (e.g., bulky/heavy products)?
- Which products or categories generate disproportionately high cancellation rates or low review scores?
- What share of catalog products have missing category names or missing Portuguese-to-English translations?

### C. Customer Purchasing Behaviour
- How many unique customers (`customer_unique_id`) placed orders compared with total order-scoped customer records (`customer_id`)?
- What is the distribution of orders per unique customer?
- How do basket size (items per order) and order value differ between one-time and repeat buyers?
- What payment methods and installment counts do different customer value tiers prefer?

### D. Customer Segmentation & Retention
- What is the repeat customer rate overall and across acquisition cohorts?
- How does monthly cohort retention decay over subsequent months?
- Which customer segments emerge from RFM (Recency, Frequency, Monetary) scoring (e.g., Champions, Loyal, At-Risk, Dormant)?
- What percentage of total revenue is driven by the top customer value segment?

### E. Regional Sales Performance
- Which Brazilian states and cities generate the highest order volume and revenue?
- Where are sellers concentrated relative to customer demand?
- How do intrastate versus interstate orders compare in freight cost, delivery time, and delay rate?
- Which states show strong order growth or high average order values?

### F. Delivery Performance & Delays
- What is the distribution of actual delivery time (purchase to customer delivery)?
- How does actual delivery time break down into operational stages: approval time, seller handling/handoff to carrier, and carrier transit time?
- What percentage of delivered orders arrive after the estimated delivery date (delivery delay rate)?
- Which states, sellers, or product categories experience the highest delay rates and longest delays?

### G. Payment Behaviour
- What is the share of orders and payment value across payment types (e.g., credit card, boleto, voucher, debit card)?
- How common are split payments (multiple `payment_sequential` records per order)?
- How does installment count vary with total order payment value?
- Do payment value totals reconcile cleanly with `SUM(item price + freight value)` per order?

### H. Customer Reviews & Satisfaction
- What is the overall distribution of review scores (1–5 stars)?
- How strongly do delivery delays (days late) correlate with lower review scores?
- How do review scores vary by product category, customer state, seller, and payment method?
- How quickly do customers receive responses to reviews (`review_answer_timestamp - review_creation_date`)?
- Do missing review comments or low scores cluster around specific order statuses or delay thresholds?

---

## 3. Non-Functional & Governance Requirements

| Requirement Area | Standard |
| --- | --- |
| **Single Source of Truth** | All KPIs implemented according to `docs/KPI_DICTIONARY.md` in PostgreSQL SQL views. |
| **Auditability** | Row-count and monetary reconciliation checks between raw CSVs, cleaned outputs, and PostgreSQL tables. |
| **Reproducibility** | Anyone cloning the repo can reproduce outputs via `requirements.txt`, `.env.example`, and documented ETL scripts. |
| **Transparency** | Explicitly document data exclusions (e.g., canceled orders, missing timestamps, unmapped categories) in every report. |
| **BI Tool Readiness** | Star-schema views and DAX specifications prepared so Power BI can connect directly to PostgreSQL without heavy Power Query rewrites. |
| **No Fabricated Insights** | Business insights must be strictly derived from verified dataset queries after Phase 2+. |

---

## 4. Acceptance Criteria for Analytical Outputs (Future Phases)

- Every dashboard metric and business chart maps back to an approved KPI ID in `docs/KPI_DICTIONARY.md`.
- Every analytical claim states the exact order status filter, date range, and denominator used.
- Exceptions and data quality caveats are surfaced alongside headline numbers.
