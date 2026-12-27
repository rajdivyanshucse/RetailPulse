# Power BI Workspace (Deferred Integration)

> **Status:** Not yet started — Microsoft Power BI Desktop is not currently installed in this environment.

This directory is prepared to receive Power BI deliverables once the PostgreSQL analytical layer and Excel validation workbooks are ready:

- `dashboards/` — `.pbix` report files (or `.pbip` project artifacts if adopted).
- `measures/` — Version-controlled DAX measure definitions and calculation group documentation.
- `documentation/` — Star schema notes, page wireframes, refresh setup, and data model specifications.

## Preparation Strategy

All KPI definitions, business rules, and PostgreSQL analytical views will be standardized upstream (`docs/KPI_DICTIONARY.md` and `sql/analytics/`) so that Power BI serves purely as a semantic/presentation layer rather than duplicating transformation logic.
