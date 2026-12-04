# InsightEngine Data Provenance & Source Lineage Report

**Document Version:** 1.0.0  
**Project:** InsightEngine (*InsightEngine: An Enterprise Decision Intelligence Platform using Agentic AI and RAG*)  
**Phase:** Phase 2 Knowledge Base Audit  
**Date:** September 10, 2026  
**File Target:** `docs/DATA_PROVENANCE_REPORT.md`  

---

## 1. Executive Summary & Non-Negotiable Provenance Rules

Data provenance is a core structural constraint of InsightEngine. Every data item, relational record, vector point, agent reasoning input, report citation, and simulation parameter must carry or inherit an unambiguous provenance classification.

Under project guidelines:
- Synthetic, derived, simulated, historical benchmark, or estimated information must **never** be represented as current Walmart internal data.
- Walmart has not provided private or proprietary internal data; all data originates from published public records, government statistics, or public research datasets.
- The Walmart M5 competition dataset represents historical benchmark data (2011–2016) and must never be characterized as current operations.
- The factual Knowledge Base remains immutable and separate from scenario simulations.

---

## 2. Four-Tier Provenance Classification Taxonomy

| Classification | Strict Definition | Authorized Usage in InsightEngine | Current Ingested Count |
| :--- | :--- | :--- | :---: |
| **`REAL_PUBLIC_DATA`** | Published public source data obtained directly from legitimate public issuers (SEC EDGAR, corporate investor relations, government statistical bureaus, public research repositories). Retained with publisher, publication date, source URL, and license terms. | Primary factual truth store for agent retrieval, baseline financial calculations, and ground-truth evidence. | **14,549 chunks** (1 source, 1 document) |
| **`DERIVED_DATA`** | Reproducible deterministic calculation, unpivoting, or mathematical transformation of identified public source data. Must record formula, algorithm version, input source lineage, and execution timestamp. | Standardized relational schemas, unpivoted time series, normalized financial ratios. | **0 records** (Processors verified in unit tests; no transformed tables committed yet) |
| **`SYNTHETIC_DATA`** | Artificially fabricated data used strictly for isolated unit testing, offline development, or CI/CD test suites where public data is absent. Must be programmatically and visually labelled synthetic. | Unit tests (`MockEmbeddingProvider`, test fixtures). Must **never** enter production Qdrant or PostgreSQL tables. | **0 records** (**NO SYNTHETIC DATA CURRENTLY INGESTED**) |
| **`SIMULATION_ASSUMPTION`** | Explicit hypothetical parameter, rule, or delta used within an isolated simulation run (e.g. +5% price change, +10% marketing spend). | Sandboxed scenario evaluation in Phase 4. Must **never** mutate source records or be cited as observed Walmart facts. | **0 records** (Simulation layer deferred to Phase 4) |

---

## 3. Data Source Categories & Lineage

The InsightEngine data ecosystem is divided into five distinct operational categories:

### A. Public Company Data
- **Issuer:** Walmart Inc.
- **Filing/Report:** FY2024 Form 10-K Annual Report (`WMT-SEC-10K-FY2024`).
- **Authority:** Filed with the U.S. Securities and Exchange Commission (SEC CIK: `0000104169`).
- **Publication Date:** March 20, 2024 (for fiscal year ended January 31, 2024).
- **Public URL:** `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000104169&type=10-K`
- **Integrity Checksum (SHA-256):** `2e044aa4fba9a18586b3de4e6b7e2281c4ed99a1ee09bb44179be8df5a18994c`
- **File Size:** 115,005,476 bytes (stored at `data/raw/company/walmartannualreport2024.pdf`).
- **Ingestion State:** **ACTUALLY INGESTED** (100 pages, 14,549 chunks, 14,549 Qdrant points).

### B. Public External Datasets
- **U.S. Census Bureau Monthly Retail Trade Survey (`US-CENSUS-MRTS`):** Open federal data measuring retail and general merchandise trade trends. (Status: *Planned / Not Yet Ingested*).
- **U.S. Bureau of Labor Statistics Consumer Price Index (`BLS-CPI-ALL-ITEMS`):** Open federal data measuring inflation and consumer price changes. (Status: *Planned / Not Yet Ingested*).
- **Target Corp & Costco Wholesale SEC Form 10-K Filings:** Public competitor disclosures. (Status: *Planned / Not Yet Ingested*).

### C. Historical Research Benchmarks (Walmart M5 Kaggle Dataset)
- **Source ID:** `M5-KAGGLE-DATASET`
- **Publisher:** Kaggle / University of Nicosia (M5 Forecasting Competition).
- **Timeframe:** May 2011 to June 2016 (historical daily sales across 10 stores in CA, TX, WI).
- **Provenance Rules:**
  - Classified strictly as `REAL_PUBLIC_DATA` (historical research benchmark).
  - Status is currently `PENDING_TERMS_REVIEW`.
  - Must **never** be presented as current Walmart internal inventory or live store operations.
  - Ingestion state: *Not Yet Ingested in Production*.

### D. Derived Data
- Processors in [`backend/app/ingestion/processors/structured.py`](file:///C:/InsightEngine/backend/app/ingestion/processors/structured.py) define wide-to-long unpivoting of daily sales series (`d_1..d_n` -> relational rows) and schema coercion. All output tables carry `provenance_class = "DERIVED_DATA"` and lineage pointers. Currently, 0 derived rows are persisted in the live database.

### E. Synthetic Data & Simulation Assumptions
- **Synthetic Data:** Strictly prohibited from entering the production knowledge base. Confirmed count: **0**.
- **Simulation Assumptions:** Strictly separated from the knowledge base. Scenarios evaluate counterfactual questions in isolated memory contexts and do not alter knowledge base vectors or relational rows.

---

## 4. Ingestion Lineage & Audit Trail for Walmart FY2024 10-K

The complete data provenance lifecycle for the ingested Walmart Form 10-K was recorded:

```
[SEC EDGAR Public Filing]
       │
       ▼ (Downloaded verbatim)
data/raw/company/walmartannualreport2024.pdf
  • SHA-256: 2e044aa4fba9a18586b3de4e6b7e2281c4ed99a1ee09bb44179be8df5a18994c
  • Size: 115,005,476 bytes
       │
       ▼ SourceRegistry.stage_raw_file()
Immutable Staging Lock (verifies SHA-256 match, prevents file overwrite)
       │
       ▼ DocumentProcessor.extract_from_pdf()
Local Text Extraction: 100 pages, 14,549 deterministic chunks (size=600, overlap=100)
       │
       ▼ compute_content_hash()
Deterministic SHA-256 text normalization for every chunk
       │
       ▼ DocumentIngestionPipeline
IngestionRun Audit Record: RUN-WMT-SEC-10K-FY2024-1789020414-87b768 (status='COMPLETED')
  • 10,020 chunks skipped (already in PostgreSQL from initial run)
  • 271 chunks reused vectors from Qdrant via PostgreSQL content_hash
  • 279 chunks deduplicated within batch
  • 3,979 unique chunks embedded via Gemini gemini-embedding-2 (768 dimensions)
  • 4,529 chunks newly indexed into Qdrant walmart_knowledge_base
  • 4,529 chunks committed to PostgreSQL document_chunks table
       │
       ▼
[Final Knowledge Base State]
  • PostgreSQL document_chunks: 14,549 rows (100% REAL_PUBLIC_DATA)
  • Qdrant Points: 14,549 vectors (100% REAL_PUBLIC_DATA)
```

---

## 5. Provenance Enforcement in Code & Schema

1. **Relational Schema Constraints (`backend/app/models/`):**
   - Every table in [`infrastructure.py`](file:///C:/InsightEngine/backend/app/models/infrastructure.py) (`sources`, `source_documents`, `document_chunks`, `provenance_records`) and [`domain.py`](file:///C:/InsightEngine/backend/app/models/domain.py) (`sales`, `products`, `reviews`, `financial_metrics`) has an explicit `provenance_class` column typed `VARCHAR(32)` with non-null defaults.
2. **Qdrant Vector Payload Constraints (`backend/app/services/vector_store.py`):**
   - Every point payload stores `"provenance_class": chunk.provenance_class`.
   - Vector searches filter by `provenance_class="REAL_PUBLIC_DATA"` by default, preventing unverified or synthetic vectors from contaminating agent retrieval.
3. **Citation Formatting Standard (`format_citation()` in `retrieval.py`):**
   - Every retrieved passage returned to agents is formatted with mandatory provenance tags:
     `[<Document Title> (<Source ID>), p. <Page> — <Provenance Class>]`
   - Example verified live:
     `[Walmart FY2024 Annual Report (Form 10-K) (WMT-SEC-10K-FY2024), p. 3 — REAL_PUBLIC_DATA]`

---

## 6. Synthetic Data Assessment & Audit Result

### Audit Question: "Was synthetic data used?"

### Exact Conclusion:
# **NO SYNTHETIC DATA IS CURRENTLY INGESTED.**

### Audit Evidence:
- **PostgreSQL `document_chunks`:** 14,549 rows. Total with `provenance_class == 'SYNTHETIC_DATA'`: **0**.
- **PostgreSQL `source_documents`:** 1 row. Total with `provenance_class == 'SYNTHETIC_DATA'`: **0**.
- **PostgreSQL `sources`:** 1 row. Total with `provenance_class == 'SYNTHETIC_DATA'`: **0**.
- **PostgreSQL Domain Tables:** 0 rows across all tables (`products`, `stores`, `sales`, `reviews`, etc.).
- **Qdrant Points:** 14,549 vectors in `walmart_knowledge_base`. Total with synthetic provenance: **0**.
- **Unit Test Isolation:** Mock embeddings (`MockEmbeddingProvider`) and synthetic test fixtures are restricted to `backend/tests/` and are never instantiated or persisted in production databases.

---

## 7. Provenance Verification Status

**PASS — 100% VERIFIED REAL PUBLIC DATA**

The InsightEngine Knowledge Base currently contains exclusively authentic, verified public records from Walmart Inc.'s official SEC Form 10-K filing. No synthetic records, ungrounded estimates, or private internal claims exist in the repository.
