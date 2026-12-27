# Project Plan — RetailPulse AI

**Project Name:** RetailPulse AI — End-to-End Retail Sales & Customer Intelligence Platform  
**Project Type:** End-to-End Data Analytics & Business Intelligence Platform  
**Dataset Source:** Brazilian E-Commerce Public Dataset by Olist (Kaggle) — *Not yet downloaded*  
**Current Phase:** Phase 1 — Project Foundation & Architecture  

---

## 1. Project Overview

RetailPulse AI is a portfolio-grade, end-to-end retail analytics and business intelligence platform designed to transform raw relational e-commerce records from the Olist public dataset into trustworthy, decision-ready business insights.

The platform follows a disciplined analytics engineering workflow:

1. Reproducible ingestion, profiling, cleaning, and validation in **Python** (`pandas`, `numpy`).
2. Structured relational storage and analytical views in **PostgreSQL** using **SQL**.
3. Ad-hoc operational reporting and reconciliation in **Microsoft Excel**.
4. Executive-level dashboards and interactive storytelling in **Microsoft Power BI** (deferred until Power BI Desktop is installed).

> **Note:** This is strictly a data analytics and BI solution. It is **not** a web application and intentionally excludes frontend/backend application frameworks (no React, Node.js, Express, or MongoDB).

---

## 2. Problem Statement

E-commerce marketplaces generate fragmented operational data across orders, line items, payments, products, sellers, customers, geolocation, and customer reviews. Without an integrated analytical pipeline:

- Revenue reporting is easily distorted by mixing item price, freight charges, payment totals, and cancelled or undelivered orders.
- Repeat purchasing and customer retention are miscalculated when order-level customer identifiers are confused with unique person-level identifiers.
- Logistics bottlenecks, regional disparities, and delivery delays remain disconnected from customer satisfaction (review scores).
- Business stakeholders lack a single source of truth for KPI definitions and consistent executive reporting.

RetailPulse AI addresses these gaps with documented KPI logic, validated relational modeling, reproducible Python ETL, and standardized SQL analytical views.

---

## 3. Objectives

1. Establish a clean, modular, version-controlled analytics repository and architecture.
2. Build a reproducible Python ETL and data validation pipeline for the Olist relational CSV files.
3. Design and implement a normalized relational schema (and analytics-ready star schema views) in PostgreSQL.
4. Define unambiguous, auditable KPIs separating item price, freight, payment value, and recognized revenue.
5. Analyze sales trends, product/category mix, regional performance, payment behavior, delivery SLAs, and customer review sentiment drivers.
6. Quantify customer purchasing behavior, repeat purchase rates, RFM segments, and cohort retention.
7. Deliver reconciled Excel workbooks and Power BI-ready semantic models/dashboard specifications (with live `.pbix` dashboards built once Power BI Desktop is available).
8. Produce clear, executive-ready business insights grounded exclusively in verified data outputs.

---

## 4. Target Users

| User Persona | Primary Needs |
| --- | --- |
| **Executive Leadership / GM** | Revenue trends, growth trajectory, marketplace health, strategic priorities. |
| **Merchandising & Category Managers** | Category/product revenue contribution, pricing patterns, AOV drivers, underperforming segments. |
| **CRM & Growth Analysts** | Customer segmentation (RFM), repeat purchase behavior, cohort retention, payment preferences. |
| **Supply Chain & Operations Managers** | Delivery lead times, delay rates vs. estimated dates, regional shipping bottlenecks, seller performance. |
| **Customer Experience (CX) Leads** | Review score distributions, impact of delivery delays on customer satisfaction. |
| **Recruiters / Technical Reviewers** | Demonstration of end-to-end engineering rigor, SQL modeling, analytical judgment, and documentation quality. |

---

## 5. Scope

### In Scope (Across Phases 1–10)
- Relational ingestion, profiling, cleaning, and validation of the 9 expected Olist CSV files.
- PostgreSQL schema design (`raw`/`staging`/`analytics` layers), constraints, and SQL analytical views.
- Core descriptive, diagnostic, cohort, and RFM analytics in Python and SQL.
- Statistical visualizations saved to `reports/figures/` and narrative insights in `reports/business_insights/`.
- Excel analytical summaries and reconciliation templates.
- Power BI data model documentation, DAX measure definitions (`powerbi/measures/`), and dashboards once Power BI Desktop is installed.

### Out of Scope (Current Plan)
- Real-time streaming ingestion or production cloud orchestration.
- Web/mobile application development (no React, Node.js, Express, MongoDB).
- Fabricated or synthetic replacement datasets.
- Claiming unverified predictive/ML accuracy prior to completing descriptive analytics and data profiling.

---

## 6. Expected Outcomes

- A clean, reproducible, well-documented GitHub portfolio repository.
- A verified PostgreSQL analytical database backed by automated data quality checks.
- A reusable SQL query library covering revenue, customers, products, logistics, payments, and reviews.
- Actionable business recommendations tied to measurable KPIs (grounded in actual data once loaded).
- Power BI-ready analytical layer with documented DAX measures and executive report layouts.

---

## 7. Complete 10-Phase Development Roadmap

| Phase | Title | Key Deliverables | Status |
| --- | --- | --- | --- |
| **Phase 1** | Project Foundation & Architecture | Repo structure, config templates, architecture, database design, KPI dictionary, roadmap, README, baseline validation tests | **Completed** |
| **Phase 2** | Data Acquisition & Initial Profiling | Download official Olist CSVs to `data/raw/`, inspect schemas, row counts, data types, nulls, duplicates, and key integrity | Not Started |
| **Phase 3** | Data Quality Assessment & Cleaning Strategy | Document anomalies, outlier rules, timestamp logic, missing category handling, geolocation deduplication strategy, order status rules | Not Started |
| **Phase 4** | Python ETL Pipeline & Validation | Modular scripts in `src/` for ingestion, cleaning, transformation, logging, and automated data quality checks | Not Started |
| **Phase 5** | PostgreSQL Database Implementation & Loading | DDL scripts in `sql/schema/`, staging tables in `sql/staging/`, idempotent Python loader, constraint & reconciliation verification | Not Started |
| **Phase 6** | SQL Analytics & KPI Views | Analytics/star-schema views in `sql/analytics/`, reusable reporting queries in `sql/reports/`, KPI reconciliation tests | Not Started |
| **Phase 7** | Exploratory Data Analysis & Statistical Insights | Jupyter notebooks and static figures examining sales trends, categories, regions, payments, reviews, and correlations | Not Started |
| **Phase 8** | Customer Segmentation, Retention & Logistics Analysis | Cohort retention analysis, RFM segmentation, repeat-purchase analysis, delivery SLA delay drivers vs. review scores | Not Started |
| **Phase 9** | Excel Reporting & Power BI Preparation / Integration | Excel pivot/reconciliation workbooks, DAX measures library, star schema documentation, and `.pbix` dashboards (once Power BI is installed) | Not Started |
| **Phase 10** | Executive Storytelling, Documentation & Portfolio Finalization | Final business insights report, executive recommendations, polished GitHub README, reproducible run guide, and final audit | Not Started |

---

## 8. Phase Gate Policy

Each phase requires explicit review and approval before starting the next phase. This prevents unverified assumptions from propagating downstream into ETL pipelines, SQL views, or executive dashboards.
