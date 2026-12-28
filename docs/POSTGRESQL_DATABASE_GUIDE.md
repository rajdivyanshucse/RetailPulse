# PostgreSQL Database Guide — RetailPulse AI

**Phase:** Phase 4 — PostgreSQL Database Design & Integration  
**Driver Stack:** Python 3.14 + SQLAlchemy 2.x + `psycopg` (v3) + PostgreSQL 19  

---

## 1. Database Architecture

PostgreSQL separates landing from constrained relational storage across two schemas:

| Schema | Purpose | Source |
| --- | --- | --- |
| `staging` | 1:1 landing tables matching the 9 Phase 3 cleaned CSVs in `data/processed/` | Loaded via `psycopg` `COPY` |
| `analytics` | Typed, indexed, PK/FK-constrained relational tables | Populated atomically from `staging` |

### Implemented Entity-Relationship Diagram (`analytics` Schema)

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ ORDER_PAYMENTS : paid_by
    ORDERS ||--o{ ORDER_REVIEWS : receives
    PRODUCTS ||--o{ ORDER_ITEMS : included_in
    SELLERS ||--o{ ORDER_ITEMS : fulfills

    CUSTOMERS {
        varchar customer_id PK
        varchar customer_unique_id
        varchar customer_zip_code_prefix
        varchar customer_city
        char customer_state
    }
    ORDERS {
        varchar order_id PK
        varchar customer_id FK
        varchar order_status
        timestamp order_purchase_timestamp
        boolean flag_has_chronology_issue
        boolean flag_delivered_missing_timestamp
    }
    ORDER_ITEMS {
        varchar order_id PK, FK
        varchar order_item_id PK
        varchar product_id FK
        varchar seller_id FK
        numeric price
        numeric freight_value
    }
    ORDER_PAYMENTS {
        varchar order_id PK, FK
        int payment_sequential PK
        varchar payment_type
        int payment_installments
        numeric payment_value
    }
    ORDER_REVIEWS {
        varchar review_id PK
        varchar order_id PK, FK
        smallint review_score
        timestamp review_creation_date
        timestamp review_answer_timestamp
    }
    PRODUCTS {
        varchar product_id PK
        varchar product_category_name
        int product_weight_g
        boolean flag_category_missing
        boolean flag_category_untranslated
    }
    SELLERS {
        varchar seller_id PK
        varchar seller_zip_code_prefix
        varchar seller_city
        char seller_state
    }
    PRODUCT_CATEGORY_TRANSLATION {
        varchar product_category_name PK
        varchar product_category_name_english
    }
    GEOLOCATION {
        varchar geolocation_zip_code_prefix
        double geolocation_lat
        double geolocation_lng
        varchar geolocation_city_normalized
        boolean flag_outside_brazil_bounds
    }
```

---

## 2. SQL Schema Scripts (`sql/schema/`)

1. `01_create_schemas.sql` — Creates `staging` and `analytics`.
2. `02_create_staging_tables.sql` — Creates all 9 `staging.*` landing tables.
3. `03_create_analytics_tables.sql` — Creates all 9 `analytics.*` typed tables.
4. `04_create_indexes.sql` — Creates 15 B-tree indexes on FK, lookup, status, and timestamp columns.
5. `05_create_constraints.sql` — Idempotently adds 8 primary keys and 6 foreign keys.

### Deliberate Constraint Limitations
- `analytics.geolocation` has no PK because multiple coordinate points per CEP prefix are expected.
- `analytics.products.product_category_name` has no FK to `product_category_translation` because 610 products have `NULL` categories and 13 products use 2 untranslated categories (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`).
- `customers`/`sellers` ZIP prefixes do not enforce FKs to `geolocation` (157 customer and 7 seller ZIP prefixes are absent from geolocation).
- Source anomalies (`1,382` order chronology inversions, `23` delivered orders missing milestone timestamps, `27` out-of-bounds geolocation rows, `9` zero-value payments, `3` `not_defined` payment types) are preserved and flagged via `flag_*` columns rather than rejected.

---

## 3. Windows PostgreSQL Setup & `.env` Configuration

1. **Verify PostgreSQL service is running** (PostgreSQL 19 detected at `C:\Program Files\PostgreSQL\19`):
   ```powershell
   Get-Service postgresql-x64-19
   # If stopped: Start-Service postgresql-x64-19
   ```

2. **Create the local database** (using `psql` with your superuser password):
   ```powershell
   & "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -h localhost -p 5432 -c "CREATE DATABASE retailpulse_ai;"
   ```

3. **Configure `.env` locally** (never commit `.env`):
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` and set your real local credentials (`POSTGRES_DB=retailpulse_ai`, `POSTGRES_USER=postgres`, `POSTGRES_PASSWORD=<your_password>`).

---

## 4. Running & Rerunning the Pipeline

```powershell
# Run full Phase 4 setup, COPY load, and validation
.\.venv\Scripts\python.exe -m src.database.run_database_setup

# Run full test suite (includes live PostgreSQL integration tests once .env is configured)
.\.venv\Scripts\python.exe -m pytest -v
```

`run_database_setup.py` is safely rerunnable: `staging.*` and `analytics.*` are refreshed inside an atomic transaction (`TRUNCATE ... RESTART IDENTITY CASCADE` + `COPY` + `INSERT`), so any failure rolls back cleanly without partial loads.
