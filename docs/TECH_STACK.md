# Technology Stack — RetailPulse AI

This document describes each selected technology, why it is chosen, and where it fits in the RetailPulse AI analytics architecture.

> **Architectural Principle:** RetailPulse AI is a pure data analytics and BI platform. Web application stacks (React, Node.js, Express, MongoDB) are intentionally excluded.

---

## 1. Core Stack Overview

| Layer | Technology | Role in Architecture | Current Environment Status |
| --- | --- | --- | --- |
| **Programming Language** | Python 3 | ETL orchestration, data cleaning, validation, statistical EDA | Installed locally (Python 3.14.8 detected) |
| **Data Processing** | Pandas | Tabular ingestion, joins, cleaning, aggregations, feature engineering | Listed in `requirements.txt` (not yet installed) |
| **Numerical Computing** | NumPy | Vectorized calculations, percentiles, missing-value and numerical ops | Listed in `requirements.txt` (not yet installed) |
| **Static Visualization** | Matplotlib & Seaborn | Exploratory plots, statistical charts, publication-ready figures | Listed in `requirements.txt` (not yet installed) |
| **Interactive Analysis** | Jupyter Notebook | Iterative profiling, EDA narratives, and hypothesis testing | Listed in `requirements.txt` (not yet installed) |
| **Relational Database** | PostgreSQL | Durable relational storage, staging/analytics layers, SQL views | Not detected on `PATH` (setup required before Phase 5) |
| **DB Connectivity** | SQLAlchemy 2.x + `psycopg` (v3) | Safe parameterized database loading and SQL execution from Python | Listed in `requirements.txt` (not yet installed) |
| **Query Language** | SQL (PostgreSQL dialect) | DDL, data quality checks, CTEs, window functions, star-schema views | Scripts planned in `sql/` (Phases 5–6) |
| **Spreadsheets / Reconciliation** | Microsoft Excel (`openpyxl` from Python) | Operational exports, pivot tables, reconciliation & business tables | `openpyxl` listed in `requirements.txt` |
| **Business Intelligence** | Microsoft Power BI Desktop | Interactive executive dashboards, DAX measures, semantic model | **Not currently installed** (deferred integration) |
| **Config & Secrets** | `python-dotenv` + `.env` | Environment-based configuration without hardcoded credentials | `.env.example` created; `python-dotenv` in `requirements.txt` |
| **Testing** | `pytest` (and stdlib `unittest`) | Structure checks, data validation tests, ETL regression tests | Baseline stdlib test created; `pytest` in `requirements.txt` |
| **Version Control** | Git & GitHub | Source control, reproducible collaboration, portfolio publishing | Git initialized on branch `main` |

---

## 2. Rationale by Technology

### Python 3, Pandas & NumPy
- Industry-standard ecosystem for tabular data wrangling, schema profiling, and repeatable ETL automation.
- Vectorized operations in Pandas/NumPy handle multi-table e-commerce datasets cleanly on local hardware.
- Clear separation of reusable pipeline code (`src/`) from exploratory notebooks (`notebooks/`).

### Matplotlib & Seaborn
- Fine-grained control over chart clarity, labeling, distributions, heatmaps (e.g., cohort retention), and correlations.
- Generates reproducible high-resolution `.png` figures in `reports/figures/` for documentation and portfolio reviews.

### Jupyter Notebook
- Ideal for transparent, step-by-step data profiling and EDA where code, visual outputs, and analyst commentary live together.
- Production transformations will live in `src/` Python modules rather than inside notebook cells.

### PostgreSQL & SQL
- Enforces relational integrity (primary keys, foreign keys, data types, constraints) across orders, items, payments, reviews, customers, products, and sellers.
- Provides a realistic SQL warehouse pattern (`staging` → `analytics` views) demonstrating window functions, CTEs, date spines, cohort SQL, and query optimization.
- Acts as the central single source of truth shared by Python, Excel, and Power BI.

### SQLAlchemy 2.x & `psycopg` (v3)
- SQLAlchemy provides clean connection pooling, engine management, and dialect abstraction.
- `psycopg[binary]` (version 3) is the modern, actively maintained PostgreSQL adapter with cleaner typing and modern Python compatibility compared with legacy `psycopg2`.

### Microsoft Excel & `openpyxl`
- Excel remains ubiquitous among business stakeholders for quick ad-hoc inspection, pivot analysis, and financial reconciliation.
- `openpyxl` enables Python scripts to export formatted `.xlsx` summaries and validation workbooks directly.

### Microsoft Power BI (Deferred Integration)
- Widely adopted enterprise BI tool for interactive executive dashboards, cross-filtering, drill-downs, and DAX-based time intelligence.
- Because Power BI Desktop is **not currently installed**, the architecture isolates business logic inside PostgreSQL SQL views and documents DAX formulas under `powerbi/measures/` so integration later is seamless.

### Git & GitHub
- Tracks code, SQL scripts, documentation, and decisions cleanly while `.gitignore` strictly prevents committing secrets, virtual environments, logs, and large data files.

---

## 3. Architecture Placement Summary

- **Ingestion & Cleaning:** Python (`src/ingestion`, `src/cleaning`, `src/validation`), Pandas, NumPy, `python-dotenv`
- **Storage & Modeling:** PostgreSQL (`sql/schema`, `sql/staging`), SQLAlchemy + `psycopg`
- **Analytics & EDA:** SQL (`sql/analytics`, `sql/reports`), Jupyter Notebook, Matplotlib, Seaborn
- **Reporting & BI:** Microsoft Excel (`openpyxl` exports), Microsoft Power BI (`powerbi/` — deferred)
- **Engineering Hygiene:** `pytest`, `unittest`, Git, GitHub
