# Data Acquisition Report — RetailPulse AI

**Phase:** Phase 2 — Data Acquisition & Initial Profiling  
**Acquisition Date (UTC):** 2026-12-27  
**Dataset Name:** Brazilian E-Commerce Public Dataset by Olist  
**Official Source URL:** https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce  
**Download Endpoint Used:** Official Kaggle public API archive download (`https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce`)  
**Storage Directory:** `data/raw/` (excluded from Git via `.gitignore`)  

---

## 1. Acquisition Summary

- **Status:** Acquired successfully (all 9 expected CSV files verified).
- **Credentials / Tokens:** None required or stored (public dataset bundle served directly by Kaggle).
- **Archive Size:** 44,717,580 bytes (42.65 MB)
- **Archive SHA-256:** `967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784`
- **Extracted CSV Count:** 9
- **Total Extracted Size:** 126,186,995 bytes (120.34 MB)
- **Total Records Across All CSVs:** 1,550,922
- **Raw Data Integrity:** Temporary zip archive deleted after extraction; all CSV files left unmodified.

---

## 2. Acquired Files Inventory

| Filename | Format | File Size (Bytes) | Size (MB) | Rows | Columns | Encoding | SHA-256 (first 16 chars) | Checksum Status |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| `olist_customers_dataset.csv` | csv | 9,033,957 | 8.6155 | 99,441 | 5 | `utf-8` | `983a422239e1712d…` | OK |
| `olist_geolocation_dataset.csv` | csv | 61,273,883 | 58.4353 | 1,000,163 | 5 | `utf-8` | `b514f6fc991b9566…` | OK |
| `olist_order_items_dataset.csv` | csv | 15,438,671 | 14.7235 | 112,650 | 7 | `utf-8` | `0bc4d068c4fe38cb…` | OK |
| `olist_order_payments_dataset.csv` | csv | 5,777,138 | 5.5095 | 103,886 | 5 | `utf-8` | `4f713964f2815dbb…` | OK |
| `olist_order_reviews_dataset.csv` | csv | 14,451,670 | 13.7822 | 99,224 | 7 | `utf-8` | `012b61c7593e34f5…` | OK |
| `olist_orders_dataset.csv` | csv | 17,654,914 | 16.8370 | 99,441 | 8 | `utf-8` | `8df58ef3d2d7e994…` | OK |
| `olist_products_dataset.csv` | csv | 2,379,446 | 2.2692 | 32,951 | 9 | `utf-8` | `3e6569628a17fbc7…` | OK |
| `olist_sellers_dataset.csv` | csv | 174,703 | 0.1666 | 3,095 | 4 | `utf-8` | `1f643d2b950373b8…` | OK |
| `product_category_name_translation.csv` | csv | 2,613 | 0.0025 | 71 | 2 | `utf-8` | `a81f0d1f27b27e72…` | OK |

Full SHA-256 checksums are recorded in [reports/dataset_manifest.json](dataset_manifest.json).

---

## 3. Acquisition Notes & Issues

- Kaggle CLI (`kaggle`) was not installed and no Kaggle API tokens were configured locally.
- An initial HTTP `HEAD` check on the Kaggle download endpoint returned `404`, while the standard `GET` request returned `HTTP 200` (`application/zip`) from Kaggle's official GCS bundle host.
- All 9 expected CSV files extracted cleanly with UTF-8 decoding and zero load failures.
- No unofficial mirrors were used.

---

## 4. Verification Checks Performed

- Confirmed every extracted CSV file matches its recorded size and SHA-256 digest via `verify_manifest_checksums()`.
- Confirmed `git status` excludes `data/raw/*.csv`.
- Confirmed zero transformations or edits were applied to raw files.
