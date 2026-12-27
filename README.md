# RetailPulse AI — End-to-End Retail Sales & Customer Intelligence Platform

> **Project Status:** Phase 1 Complete (Foundation & Architecture) — Dataset **not yet downloaded**; ETL pipelines, SQL scripts, and dashboards have **not yet been implemented**.

RetailPulse AI is a portfolio-grade, end-to-end **data analytics and business intelligence** platform built around the real-world [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

This is strictly a **data analytics & BI project** (Python, SQL, PostgreSQL, Excel, Power BI) — **not** a MERN or web application.

---

## Problem Statement

E-commerce marketplaces produce fragmented operational records across orders, items, payments, products, sellers, customers, geolocation, and reviews. Ad-hoc reporting on raw CSVs frequently introduces:

- Double-counting or confusion between item price, freight, payment value, and recognized revenue.
- Misleading repeat-customer and retention metrics when order-level IDs are confused with unique customer accounts.
- Disconnected visibility between delivery delays, regional bottlenecks, and customer review ratings.

RetailPulse AI solves this by establishing a reproducible Python ETL pipeline, a validated PostgreSQL analytical warehouse, audited SQL KPI views, Excel reporting summaries, and Power BI-ready semantic models.

---

## Features Planned (Across Phases 2–10)

- **Automated Data Profiling & Quality Checks:** Schema verification, null/duplicate audits, key integrity checks, and financial reconciliation.
- **Modular Python ETL Pipeline:** Clean ingestion, transformation, geolocation deduplication, logging, and validation under `src/`.
- **PostgreSQL Relational Warehouse:** Layered `raw` → `staging` → `analytics` schemas with star-schema fact/dimension views.
- **Sales & Revenue Intelligence:** Monthly/quarterly trends, MoM/YoY growth, AOV, category contribution, and item-vs-freight-vs-payment reconciliation.
- **Customer Intelligence:** Unique customer metrics, repeat purchase rate, cohort retention heatmaps, and RFM segmentation.
- **Logistics & CX Diagnostics:** Approval/handling/transit durations, delivery delay rates, regional shipping patterns, and delay impact on review scores.
- **Payment Behaviour Analysis:** Payment type mix, split payments, and installment distribution analysis.
- **Excel & Power BI Deliverables:** Reconciled Excel workbooks, versioned DAX measures, and executive dashboards *(Power BI Desktop is not yet installed; integration is prepared for Phase 9)*.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Language & Processing | Python 3, Pandas, NumPy |
| Visualization & Notebooks | Matplotlib, Seaborn, Jupyter Notebook |
| Database & Querying | PostgreSQL, SQL (SQLAlchemy 2.x + `psycopg` v3) |
| Reporting & BI | Microsoft Excel (`openpyxl`), Microsoft Power BI *(deferred)* |
| Engineering & Version Control | `python-dotenv`, `pytest`, Git, GitHub |

See [docs/TECH_STACK.md](docs/TECH_STACK.md) for the rationale behind each choice.

---

## Architecture Diagram

```mermaid
flowchart LR
    A["Raw CSV Dataset<br/>(Olist Kaggle Source)<br/>data/raw/"] --> B["Python ETL Pipeline<br/>(Ingestion, Cleaning,<br/>Transformation, Validation)<br/>src/"]
    B --> C["Processed & Validated Files<br/>data/processed/"]
    B --> D["PostgreSQL Database<br/>(raw, staging,<br/>analytics schemas)"]
    D --> E["SQL Analytics & KPI Views<br/>sql/"]
    E --> F["Python EDA & Figures<br/>notebooks/ & reports/"]
    E --> G["Microsoft Excel<br/>(openpyxl)"]
    E --> H["Microsoft Power BI<br/>(Deferred — Not Installed)<br/>powerbi/"]
    F --> I["Business Insights &<br/>Recommendations"]
    G --> I
    H --> I
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for layer responsibilities and design principles.

---

## Repository Structure

```text
RetailPulse/
├── data/
│   ├── raw/                  # Unmodified Olist CSVs (ignored by Git; not downloaded yet)
│   ├── processed/            # Cleaned ETL outputs (ignored by Git)
│   └── README.md             # Dataset source notes and expected files
├── notebooks/                # Jupyter notebooks for profiling and EDA (planned)
├── src/
│   ├── config/               # Environment & path configuration (planned)
│   ├── ingestion/            # CSV loading & DB ingestion modules (planned)
│   ├── cleaning/             # Data cleaning modules (planned)
│   ├── transformation/       # Feature engineering & shaping modules (planned)
│   ├── validation/           # Data quality & reconciliation checks (planned)
│   └── utils/                # Logging & shared helpers (planned)
├── sql/
│   ├── schema/               # PostgreSQL DDL scripts (planned)
│   ├── staging/              # Staging layer SQL (planned)
│   ├── analytics/            # Star-schema & KPI views (planned)
│   └── reports/              # Reusable reporting queries (planned)
├── powerbi/
│   ├── dashboards/           # .pbix / .pbip files (deferred)
│   ├── measures/             # Versioned DAX measures (planned)
│   ├── documentation/        # BI model & layout specs (planned)
│   └── README.md             # Deferred integration notes
├── reports/
│   ├── figures/              # Saved Matplotlib/Seaborn charts (planned)
│   └── business_insights/    # Narrative insight reports (planned)
├── docs/
│   ├── PROJECT_PLAN.md       # Overview, scope & 10-phase roadmap
│   ├── BUSINESS_REQUIREMENTS.md
│   ├── TECH_STACK.md
│   ├── DATABASE_DESIGN.md    # Initial unverified relational design & ER diagram
│   ├── KPI_DICTIONARY.md     # KPI formulas & financial metric distinctions
│   └── ARCHITECTURE.md       # End-to-end architecture diagram & principles
├── tests/
│   └── test_project_structure.py
├── logs/                     # Runtime logs (ignored by Git)
├── requirements.txt          # Python dependency baseline
├── .gitignore                # Excludes secrets, venvs, caches, logs & data
├── .env.example              # PostgreSQL & path config template (placeholders only)
├── README.md
└── PROJECT_STATUS.md         # Live phase tracking
```

---

## Dataset Source

- **Dataset:** Brazilian E-Commerce Public Dataset by Olist
- **URL:** https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- **Status:** **Not yet downloaded.** Scheduled for acquisition and profiling in Phase 2.

No fabricated data, row counts, or analytical findings are included in this repository.

---

## Setup Instructions

> **Prerequisites:** Python 3.x and Git. PostgreSQL is required starting in Phase 5; Microsoft Power BI Desktop is optional/deferred until Phase 9.

1. **Clone the repository**
   ```powershell
   git clone https://github.com/rajdivyanshucse/RetailPulse.git
   cd RetailPulse
   ```

2. **Create and activate a virtual environment (Windows PowerShell)**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Upgrade `pip` and install dependencies**
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Configure local environment variables**
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` locally with your PostgreSQL settings when PostgreSQL is ready. Never commit `.env`.

5. **Run baseline repository validation**
   ```powershell
   python -m unittest discover -s tests -v
   ```

---

## Development Roadmap

| Phase | Title | Status |
| --- | --- | --- |
| Phase 1 | Project Foundation & Architecture | **Completed** |
| Phase 2 | Data Acquisition & Initial Profiling | Not Started |
| Phase 3 | Data Quality Assessment & Cleaning Strategy | Not Started |
| Phase 4 | Python ETL Pipeline & Validation | Not Started |
| Phase 5 | PostgreSQL Database Implementation & Loading | Not Started |
| Phase 6 | SQL Analytics & KPI Views | Not Started |
| Phase 7 | Exploratory Data Analysis & Statistical Insights | Not Started |
| Phase 8 | Customer Segmentation, Retention & Logistics Analysis | Not Started |
| Phase 9 | Excel Reporting & Power BI Preparation / Integration | Not Started |
| Phase 10 | Executive Storytelling, Documentation & Portfolio Finalization | Not Started |

---

## Current Implementation Status

- **Completed:** Repository architecture, `.gitignore`, `.env.example`, `requirements.txt`, core documentation (`docs/`), `data/README.md`, `powerbi/README.md`, `README.md`, `PROJECT_STATUS.md`, and baseline structure validation tests.
- **Not Yet Started:** Dataset download, data profiling, ETL implementation, PostgreSQL setup/loading, SQL views, EDA notebooks, Excel exports, and Power BI dashboards.

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for the detailed checklist.
