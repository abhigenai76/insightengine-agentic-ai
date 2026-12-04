# InsightEngine — Data Layer & Knowledge Base Staging

This directory holds raw public source artifacts, manifests, provenance schemas, and local runtime storage for **InsightEngine**.

For overall system architecture and collaborator setup, see the [Root README](../README.md) and [Automotive Temporal & Provenance Policy](../docs/AUTOMOTIVE_TEMPORAL_AND_PROVENANCE_POLICY.md).

> **Runtime Authority:** Files in `data/` are staging artifacts and local caches—not the authoritative query database. At runtime, structured facts and metadata reside in **PostgreSQL**, and dense 768-dimensional Cosine embeddings reside in **Qdrant**.

---

## Provenance & Temporal Governance

Every record and claim must carry one of the four classes defined in [`provenance_schema.json`](./provenance_schema.json):

| Class | Meaning | Can Be Cited as Observed Fact? |
|---|---|---|
| `REAL_PUBLIC_DATA` | Published external primary source (SEC, NHTSA, EPA/DOE, corporate disclosure) | Yes — with source ID and date |
| `DERIVED_DATA` | Reproducible Python calculation from identified `REAL_PUBLIC_DATA` | Yes — labelled as derived with formula |
| `SYNTHETIC_DATA` | Artificial fixture for automated tests only | Never |
| `SIMULATION_ASSUMPTION` | Explicit hypothetical input to a what-if scenario | Never |

For Automotive NHTSA complaints and recalls, records are temporally segmented by `filing_date` / `report_received_date` into `CY2023_HISTORICAL` (`<= 2023-12-31`) and `RETROSPECTIVE_LIFECYCLE` (`> 2023-12-31`). Voluntary NHTSA complaints are never represented as failure rates or satisfaction scores.

---

## Datasets Overview

### 1. Automotive BEV Domain (`data/raw/automotive/`)
Catalogued in [`data/raw/automotive/manifest.json`](raw/automotive/manifest.json) (26 authentic public artifacts, ~16.69 MB total):
- **Narrative Filings & Releases (5 chunked sources → 4,037 chunks & Qdrant points):**
  - Ford FY2023 Form 10-K (`1,310` chunks)
  - Rivian FY2023 Form 10-K (`931` chunks)
  - GM FY2023 Form 10-K (`925` chunks)
  - Tesla FY2023 Form 10-K (`849` chunks)
  - Ford Q4/CY2023 U.S. Sales Release (`22` chunks)
- **Structured-Only Sources (21 sources → 0 fabricated chunks):**
  - EPA/DOE Fuel Economy MY2023 (`21` configurations across `6` models)
  - NHTSA NCAP 5-Star Safety Ratings (`6` records)
  - NHTSA ODI Consumer Complaints (`1,611` records: `646` CY2023 + `965` Retrospective)
  - NHTSA Safety Recalls (`36` records: `11` CY2023 + `25` Retrospective)
  - SEC Form 8-K Ex. 99 & Sales Disclosures (`22` sales metrics)
  - Audited Company & Segment Financials (`7` financial metrics)

### 2. Walmart Retail Domain (`data/raw/company/`)
- **Source:** Walmart Inc. FY2024 Annual Report / Form 10-K (`WMT-SEC-10K-FY2024` in [`source_catalog.csv`](./source_catalog.csv)).
- **Baseline:** `14,549` verified document chunks in PostgreSQL and `walmart_knowledge_base` Qdrant collection.
- **Acquiring `walmartannualreport2024.pdf` (109.68 MB — excluded from standard Git due to GitHub's 100 MB limit):**
  1. Download the official FY2024 Walmart Annual Report PDF from Walmart Investor Relations (`https://corporate.walmart.com/investors/financial-information/annual-reports-and-proxies`).
  2. Save as `data/raw/company/walmartannualreport2024.pdf`.
  3. Verify SHA-256 checksum matches `2e044aa4fba9a18586b3de4e6b7e2281c4ed99a1ee09bb44179be8df5a18994c`.

---

## Local Runtime Artifacts (Not Versioned in Git)

- `data/qdrant_storage/`: Local Qdrant disk storage (`active_storage/` holds `automotive_knowledge_base` and `walmart_knowledge_base`; `staging/` is a pre-automotive backup).
- `data/qdrant_snapshots/`: Local Qdrant collection snapshot (`walmart_knowledge_base`).
- `data/reports/`: Locally generated Executive Decision Report PDFs (runtime outputs and test artifacts).
- `data/raw/airline/`: Locally retained airline exploration files (inactive domain).

---

## Verification & Ingestion Commands

Run from the repository root (`C:\InsightEngine`) using the backend virtual environment:

```powershell
# Verify all 26 automotive files match manifest.json byte sizes and SHA-256 hashes
.\backend\.venv\Scripts\python.exe backend\scripts\verify_automotive_manifest.py

# Validate data/source_catalog.csv against data/provenance_schema.json
.\backend\.venv\Scripts\python.exe backend\scripts\validate_source_catalog.py

# Inspect live PostgreSQL and Qdrant knowledge base counts
.\backend\.venv\Scripts\python.exe backend\scripts\inspect_knowledge_base.py
```

**Fresh Database / Qdrant Ingestion (New Setup Only — requires PostgreSQL + running Qdrant + `GEMINI_API_KEY`):**
```powershell
# 1. Automotive structured records (26 sources, 7 relational tables)
.\backend\.venv\Scripts\python.exe backend\scripts\ingest_automotive_data.py

# 2. Automotive narrative RAG (Ford 10-K pilot + remaining 4 narrative docs)
.\backend\.venv\Scripts\python.exe backend\scripts\ingest_automotive_pilot.py
.\backend\.venv\Scripts\python.exe backend\scripts\ingest_automotive_remaining.py

# 3. Walmart FY2024 Annual Report PDF
.\backend\.venv\Scripts\python.exe backend\scripts\ingest_knowledge_base.py `
  --source-id WMT-SEC-10K-FY2024 `
  --file-path data\raw\company\walmartannualreport2024.pdf `
  --domain company `
  --title "Walmart FY2024 Form 10-K" `
  --document-type "10-K"
```
