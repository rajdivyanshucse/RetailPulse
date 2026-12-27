# Data Cleaning Strategy — RetailPulse AI

**Phase:** Phase 3 — Data Cleaning & Preprocessing  
**Source:** `data/raw/*.csv` (immutable; verified via SHA-256)  
**Output:** `data/processed/*_clean.csv`  
**Entry Point:** `.\.venv\Scripts\python.exe -m src.cleaning.run_cleaning`

---

## 1. Guiding Principles

1. **Preserve Raw Truth:** Never overwrite, edit, or delete files in `data/raw/`. Every pipeline run verifies raw SHA-256 checksums before and after processing.
2. **Non-Destructive Cleaning:** Prefer explicit boolean audit flags (`flag_*`) over silent row deletion or value imputation. Drop rows *only* when an exact duplicate adds zero information (`geolocation`).
3. **No Blanket Imputation:** Never apply blanket `fillna(0)`, never fabricate delivery timestamps, and never invent missing English product category translations.
4. **Separate Financial Concepts:** Keep `order_items.price`, `order_items.freight_value`, and `order_payments.payment_value` strictly distinct at full precision.
5. **Respect Real Relational Grain:** Preserve repeated `customer_unique_id` values, multi-item orders, split payments, and multi-review orders under their true composite keys.
6. **Fail-Safe Reruns:** Export cleaned CSVs to `data/processed/_staging/`, validate reloaded CSVs (including leading-zero round-trip checks), and promote outputs only after every error-level check passes.

---

## 2. Module Architecture

```text
src/
├── config/
│   └── cleaning_config.py          # Paths, schemas, keys, bounds, policies
├── cleaning/
│   ├── identifier_cleaning.py      # String IDs & 5-char zero-padded CEP prefixes
│   ├── categorical_cleaning.py     # Trimming, casing, ASCII city helper, categories
│   ├── date_cleaning.py            # Datetime parsing & chronology flags
│   ├── datatype_standardization.py # float64 measures & nullable Int64 fields
│   ├── duplicates.py               # Exact dedup & repeated-key auditing
│   ├── missing_values.py           # Declarative missing-value policy enforcement
│   ├── business_rules.py           # Domain-specific non-destructive flags
│   ├── cleaning_pipeline.py        # Controlled orchestration & staged export
│   └── run_cleaning.py             # Single CLI entry point
└── validation/
    ├── data_quality_checks.py      # Dimensions, PKs, formats, ranges, CSV round-trip
    ├── relationship_checks.py      # FK integrity, cardinality, preservation audits
    └── cleaning_audit.py           # JSON + Markdown audit & decisions generators
```

---

## 3. Dataset-by-Dataset Strategy Summary

| Table | Cleaned Output | Key Strategy |
| --- | --- | --- |
| `product_category_translation` | `product_category_translation_clean.csv` | Preserve PT & EN mappings; flag unmatched PT categories in `products`; do not invent translations. |
| `customers` | `customers_clean.csv` | Preserve `customer_id` & `customer_unique_id`; 5-char zero-padded ZIP strings; normalize city/state; never merge customers. |
| `sellers` | `sellers_clean.csv` | Preserve `seller_id`; 5-char zero-padded ZIP strings; normalize city/state. |
| `products` | `products_clean.csv` | Preserve `product_id`, Portuguese category names, and source `lenght` column spelling; nullable `Int64` dimensions; flag missing/untranslated categories and zero weights. |
| `geolocation` | `geolocation_clean.csv` | Remove **exact duplicate rows** only; preserve 5-char ZIP strings; add `geolocation_city_normalized` (ASCII-folded) keeping original city; flag out-of-bounds Brazil coords (`lat [-34, 6]`, `lng [-75, -32]`) without deleting. |
| `orders` | `orders_clean.csv` | Parse naive local timestamps (`NaT` preserved); retain all order statuses; flag chronological inversions and missing milestone timestamps on delivered orders. |
| `order_items` | `order_items_clean.csv` | Preserve IDs as strings (incl. `order_item_id`); keep `price` and `freight_value` separate at full precision; flag `price<=0`, `freight<0`, `freight==0`. |
| `order_payments` | `order_payments_clean.csv` | Preserve multiple/split payment rows; keep `payment_type` categorical; flag `payment_value<=0`, `installments==0`, `not_defined`, `installments>12`. |
| `order_reviews` | `order_reviews_clean.csv` | Use composite key `(review_id, order_id)`; preserve multi-review orders & null comments; flag comment presence, invalid scores, and `answer < creation`. |

---

## 4. Documented ZIP-Level Geolocation Aggregation Strategy (For Future Phases)

Raw/deduplicated `geolocation_clean.csv` intentionally retains multiple coordinates per ZIP prefix for full auditability. When a 1-row-per-ZIP lookup is needed (Phases 4+), `src.cleaning.business_rules.build_geolocation_zip_summary()` implements the approved strategy:

1. Exclude rows where `flag_outside_brazil_bounds == True`.
2. Group by 5-character `geolocation_zip_code_prefix`.
3. Compute `median(geolocation_lat)` and `median(geolocation_lng)` (robust against residual coordinate outliers).
4. Select modal `geolocation_state` and modal `geolocation_city_normalized`.

---

## 5. How to Run Safely (Windows PowerShell)

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Execute the full reproducible Phase 3 pipeline
.\.venv\Scripts\python.exe -m src.cleaning.run_cleaning

# Run all Phase 1, Phase 2, and Phase 3 automated tests
.\.venv\Scripts\python.exe -m pytest -v
```

Generated artifacts:
- `data/processed/*_clean.csv` (ignored by Git)
- [reports/cleaning_audit_report.md](../reports/cleaning_audit_report.md)
- [reports/cleaning_decisions.md](../reports/cleaning_decisions.md)
- [reports/cleaning_audit.json](../reports/cleaning_audit.json)
