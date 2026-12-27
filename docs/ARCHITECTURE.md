# System Architecture — RetailPulse AI

This document illustrates the end-to-end data analytics and business intelligence architecture for **RetailPulse AI**.

---

## 1. End-to-End Pipeline Architecture

```mermaid
flowchart LR
    A["Raw CSV Dataset<br/>(Olist Kaggle Source)<br/>data/raw/"] --> B["Python ETL Pipeline<br/>(Ingestion, Cleaning,<br/>Transformation, Validation)<br/>src/"]
    B --> C["Processed & Validated Files<br/>(Audit Exports)<br/>data/processed/"]
    B --> D["PostgreSQL Database<br/>(raw, staging,<br/>analytics schemas)"]
    D --> E["SQL Analytics & KPI Views<br/>(Star Schema Views,<br/>CTEs, Cohorts, RFM)<br/>sql/"]
    E --> F["Python EDA & Figures<br/>(Jupyter, Matplotlib,<br/>Seaborn)<br/>notebooks/ & reports/"]
    E --> G["Microsoft Excel<br/>(Reconciliation &<br/>Pivot Summaries)<br/>openpyxl"]
    E --> H["Microsoft Power BI<br/>(Deferred — Not Installed)<br/>powerbi/"]
    F --> I["Business Insights &<br/>Executive Recommendations<br/>reports/business_insights/"]
    G --> I
    H --> I
```

---

## 2. Architecture Layers

### Layer 1: Raw Data Zone (`data/raw/`)
- Immutable landing location for the 9 expected Olist CSV files downloaded from Kaggle (**not yet downloaded**).
- Excluded from Git via `.gitignore`.

### Layer 2: Python ETL & Validation Layer (`src/`)
Modular package separation keeps logic testable and reusable:
- `src/config/` — Environment loading (`python-dotenv`), paths, constants, and database URL construction.
- `src/ingestion/` — Schema-aware CSV readers (preserving string IDs and leading zeros in zip codes) and PostgreSQL loading routines.
- `src/cleaning/` — Null handling, whitespace/casing normalization, timestamp parsing, typo standardization, and deduplication rules.
- `src/transformation/` — Geolocation aggregation, English category mapping, delivery SLA durations, RFM/cohort features, and table shaping.
- `src/validation/` — Row-count checks, primary/foreign key integrity checks, financial reconciliation (`price + freight` vs. `payment_value`), and anomaly assertions.
- `src/utils/` — Logging setup, file helpers, and formatting utilities.

### Layer 3: Relational Data Warehouse (`PostgreSQL` + `sql/`)
- `sql/schema/` — DDL scripts creating schemas (`raw`, `staging`, `analytics`), tables, constraints, and indexes.
- `sql/staging/` — SQL staging cleanup and reconciliation scripts.
- `sql/analytics/` — Standardized KPI views and star-schema fact/dimension views aligned to `docs/KPI_DICTIONARY.md`.
- `sql/reports/` — Reusable business query templates for ad-hoc analysis and stakeholder questions.

### Layer 4: Analytical Exploration & Reporting (`notebooks/`, `reports/`, Excel)
- **Jupyter Notebooks (`notebooks/`):** Profiling, EDA narratives, statistical checks, and cohort/RFM deep dives.
- **Static Figures (`reports/figures/`):** Publication-ready Matplotlib/Seaborn charts generated reproducibly from verified queries.
- **Microsoft Excel:** Formatted reconciliation workbooks and operational summary sheets produced via `openpyxl`.

### Layer 5: BI Presentation Layer (`powerbi/` — Deferred)
- Microsoft Power BI Desktop is **not currently installed** in this environment.
- PostgreSQL `analytics` views serve as the semantic contract so Power BI can connect via DirectQuery or Import mode later with minimal Power Query logic.
- DAX measures and dashboard specs will be stored under `powerbi/measures/` and `powerbi/documentation/`.

---

## 3. Design Principles

1. **Single Source of Truth:** KPI definitions live in `docs/KPI_DICTIONARY.md` and are implemented once in PostgreSQL `analytics` views.
2. **Prevent Fan-Out Bugs:** Never join `order_items`, `order_payments`, and `order_reviews` directly at raw line grain; aggregate to `order_id` or build grain-specific fact views.
3. **Configuration Over Hardcoding:** Database credentials and environment paths come strictly from `.env` (templated by `.env.example`).
4. **Immutable Raw Zone:** Source CSVs are never edited in place.
5. **No Web App Bloat:** Strictly analytics and BI tooling — no React, Node.js, Express, or MongoDB.
6. **Reproducibility First:** Code, SQL, documentation, and dependency bounds are version-controlled; large datasets, logs, caches, and secrets are ignored.
