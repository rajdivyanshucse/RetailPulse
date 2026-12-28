-- RetailPulse AI — Phase 4: Create Database Schemas
-- Separates cleaned CSV landing tables (staging) from constrained relational tables (analytics).

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;
