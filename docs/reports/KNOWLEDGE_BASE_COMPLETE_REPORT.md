# InsightEngine Unified Walmart Knowledge Base Complete Audit & Verification Report

**Document Version:** 1.0.0  
**Project:** InsightEngine (*InsightEngine: An Enterprise Decision Intelligence Platform using Agentic AI and RAG*)  
**Phase:** Phase 2 Knowledge Base Audit & Provenance Verification  
**Audit Timestamp:** 2026-09-10T12:05:00+05:30  
**Operating Environment:** Windows (PowerShell, Python 3.14.2, PostgreSQL 16+, Qdrant 1.13+, Next.js 16.3.4)  
**File Target:** `docs/KNOWLEDGE_BASE_COMPLETE_REPORT.md`  

---

## 1. Knowledge Base Overview

InsightEngine implements a single, unified enterprise decision intelligence knowledge base for Walmart. It couples relational audit and provenance tracking in PostgreSQL with semantic vector embeddings in Qdrant. 

All ingested data conforms strictly to project non-negotiables:
- Single shared knowledge base (no per-agent databases or isolated truth stores).
- Strict provenance labelling across all tables, vector points, and retrieved citations.
- Production embedding using Google Gemini `gemini-embedding-2` at 768 dimensions.
- Zero mock or synthetic data in production tables.
- Guaranteed re-embedding avoidance via deterministic local chunking, SHA-256 hashing, and database-level vector reuse.

---

## 2. Architecture

The knowledge base architecture separates storage, indexing, and role-oriented access:

1. **Relational Storage (PostgreSQL - `insightengine`):**
   - *Tier A (Domain Entities):* Relational models for structured retail data (`products`, `stores`, `sales`, `prices`, `reviews`, `financial_metrics`, `competitors`, `market_documents`).
   - *Tier B (Infrastructure Metadata):* Catalog entries (`sources`), ingested files (`source_documents`), chunk text and hashes (`document_chunks`), execution audit trails (`ingestion_runs`), and data lineage records (`provenance_records`).
2. **Vector Store (Qdrant - `walmart_knowledge_base`):**
   - Single collection storing 768-dimensional float vectors with cosine distance.
   - Deterministic point IDs (UUIDv5) mapped from canonical chunk IDs.
   - Rich payloads carrying document title, source ID, page numbers, text content, domain, and provenance class.
3. **Role-Oriented Access Layer (`KnowledgeBaseRetrievalService`):**
   - One interface providing domain-filtered retrieval views for CEO (`company`), Finance (`finance`, `company`, `sales`), Market (`market`), Customer (`customers`), and Competitor (`competitors`) roles over the same collection.

---

## 3. PostgreSQL Layer

### Verified Infrastructure State
- **Database Server:** PostgreSQL running on `localhost:5432`
- **Database Name:** `insightengine`
- **Active Connection:** Verified connected (via `scripts/inspect_knowledge_base.py`)
- **Alembic Revisions:**
  - `0001_initial_kb`: Baseline 14 tables (domain entities and infrastructure)
  - `0002_add_content_hash`: `content_hash` column and index on `document_chunks`

| PostgreSQL Table Name | Table Type | Verified Row Count | Status |
| :--- | :--- | :---: | :---: |
| `sources` | Infrastructure | **1** | Verified (`WMT-SEC-10K-FY2024`, status: `INGESTED`) |
| `source_documents` | Infrastructure | **1** | Verified (`DOC-WMT-SEC-10K-FY2024`, 100 pages, format: `PDF`) |
| `document_chunks` | Infrastructure | **14,549** | Verified (Index range 0 to 14,548; pages 1 to 100) |
| `document_chunks` (with vector_id) | Infrastructure | **14,549** | Verified (100% of chunks have vector links) |
| `document_chunks` (with content_hash) | Infrastructure | **14,549** | Verified (100% of chunks have SHA-256 hashes) |
| `ingestion_runs` | Infrastructure / Audit | **1** | Verified (`RUN-WMT-SEC-10K-FY2024-1789020414-87b768`, `COMPLETED`) |
| `provenance_records` | Infrastructure / Audit | **0** | Verified |
| `products` | Domain Entity (Tier A) | **0** | Verified |
| `stores` | Domain Entity (Tier A) | **0** | Verified |
| `sales` | Domain Entity (Tier A) | **0** | Verified |
| `prices` | Domain Entity (Tier A) | **0** | Verified |
| `calendar_events` | Domain Entity (Tier A) | **0** | Verified |
| `reviews` | Domain Entity (Tier A) | **0** | Verified |
| `financial_metrics` | Domain Entity (Tier A) | **0** | Verified |
| `competitors` | Domain Entity (Tier A) | **0** | Verified |
| `market_documents` | Domain Entity (Tier A) | **0** | Verified |

---

## 4. Qdrant Layer

### Verified Vector Store State
- **Qdrant Server:** Running on `localhost:6333`
- **Collection Name:** `walmart_knowledge_base`
- **Connection Status:** Verified connected
- **Points Count:** **14,549** points
- **Vector Dimension:** **768** floats
- **Distance Metric:** **Cosine**
- **Payload Indexing:** Payload indices configured for `source_id`, `domain`, `provenance_class`, and `document_id`.
- **Payload Contents:** Every point contains `chunk_id`, `document_id`, `source_id`, `chunk_index`, `page_number`, `text_content`, `token_count`, `provenance_class`, `domain`, `title`, and `source_url`.

---

## 5. Source Catalogue

The machine-readable source catalogue is maintained at [`data/knowledge_base/source_catalog.csv`](file:///C:/InsightEngine/data/knowledge_base/source_catalog.csv):

| Source ID | Source Name | Publisher | Domain | Provenance | Actual Data Present? | Synthetic? |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| `WMT-SEC-10K-FY2024` | Walmart FY2024 Annual Report (Form 10-K) | U.S. SEC / Walmart Inc. | company / finance | `REAL_PUBLIC_DATA` | **YES** | **NO** |
| `WMT-IR-PRESS-Q4FY2024` | Walmart Q4 FY2024 Earnings Press Release | Walmart Inc. | finance | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `WMT-SEC-EDGAR-HUB` | Walmart SEC EDGAR Filings Hub | U.S. SEC | finance | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `WMT-SEC-10Q-Q3FY2025` | Walmart Q3 FY2025 Form 10-Q | U.S. SEC | finance | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `WMT-IR-ANNUAL-REPORT-PAGE` | Walmart IR Annual Reports Page | Walmart Inc. | company | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `WMT-ESG-FY2024` | Walmart FY2024 ESG Report | Walmart Inc. | company | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `M5-KAGGLE-DATASET` | M5 Forecasting Accuracy Dataset | Walmart / Kaggle | sales | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `US-CENSUS-MRTS` | Monthly Retail Trade Survey (MRTS) | U.S. Census Bureau | market | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `BLS-CPI-ALL-ITEMS` | Consumer Price Index (All Urban) | U.S. BLS | market | `REAL_PUBLIC_DATA` | **NO** | **NO** |
| `WMT-DEF14A-FY2024` | Walmart FY2024 Proxy Statement (DEF 14A) | U.S. SEC | company | `REAL_PUBLIC_DATA` | **NO** | **NO** |

---

## 6. Public Dataset Inventory

### Categorization of Data Sources

1. **PUBLIC COMPANY DATA (Actually Ingested):**
   - **`WMT-SEC-10K-FY2024`**: Official SEC Form 10-K filing of Walmart Inc. for FY2024. Contains revenue, balance sheet, risk disclosures, segment discussions, and governance information. Retained verbatim at `data/raw/company/walmartannualreport2024.pdf`.

2. **PUBLIC EXTERNAL DATASETS (Planned / Not Yet Ingested):**
   - **`US-CENSUS-MRTS`**: U.S. Census Bureau Monthly Retail Trade Survey. (Planned).
   - **`BLS-CPI-ALL-ITEMS`**: U.S. Bureau of Labor Statistics Consumer Price Index. (Planned).
   - **`M5-KAGGLE-DATASET`**: Historical competition sales data (May 2011 – June 2016). (Pending terms review; strictly labelled historical benchmark).

3. **DERIVED DATA (Processors Ready / 0 Committed Rows):**
   - Structured processor routines for wide-to-long transformation of time series data are implemented and unit-tested; no transformed tables have been populated yet.

4. **SYNTHETIC DATA (0 Rows / Excluded from Production):**
   - Zero synthetic rows in PostgreSQL or Qdrant. Test mocks are restricted to `backend/tests/`.

5. **SIMULATION ASSUMPTIONS (Deferred to Phase 4):**
   - Scenario parameters (e.g. price shifts, demand elasticities) will be evaluated in-memory and will never alter base knowledge base tables.

---

## 7. Walmart 10-K Ingestion Evidence

The verified evidence of the real Walmart FY2024 Form 10-K ingestion is as follows:

- **Source ID:** `WMT-SEC-10K-FY2024`
- **Document ID:** `DOC-WMT-SEC-10K-FY2024`
- **Provenance Classification:** `REAL_PUBLIC_DATA`
- **Total Processed Chunks:** **14,549**
- **Existing Chunks Skipped:** **10,020** (chunks from prior interrupted run skipped with zero re-embedding)
- **Existing Vectors Reused:** **271** (matched existing `content_hash` in PostgreSQL; vectors retrieved from Qdrant)
- **Intra-Document Duplicate Chunks:** **279** (repeated text embedded only once per batch)
- **Newly Embedded Through Gemini:** **3,979** (unique chunks dispatched to `batchEmbedContents`)
- **Newly Indexed into Qdrant:** **4,529**
- **Ingestion Status:** **COMPLETED**
- **Embedding Model:** `gemini-embedding-2`
- **Embedding Dimension:** `768`
- **Qdrant Collection:** `walmart_knowledge_base`
- **Raw File Path:** `C:\InsightEngine\data\raw\company\walmartannualreport2024.pdf`
- **Raw File Size:** `115,005,476` bytes
- **Raw File Checksum (SHA-256):** `2e044aa4fba9a18586b3de4e6b7e2281c4ed99a1ee09bb44179be8df5a18994c`
- **Database Match:** Exact match with `source_documents.raw_file_sha256`.

---

## 8. Structured Data Inventory

| Domain Table | Intended Scope | Current Records | Ingestion Status |
| :--- | :--- | :---: | :--- |
| `products` | Product catalog, department, category, SKU attributes | **0** | Planned / Not Yet Ingested |
| `stores` | Store locations, formats, states, regions | **0** | Planned / Not Yet Ingested |
| `sales` | Historical daily sales transactions | **0** | Planned / Not Yet Ingested |
| `prices` | Historical item sell prices | **0** | Planned / Not Yet Ingested |
| `calendar_events` | Holidays, sporting events, SNAP food stamp windows | **0** | Planned / Not Yet Ingested |
| `reviews` | Customer feedback, sentiment scores, ratings | **0** | Planned / Not Yet Ingested |
| `financial_metrics` | Structured balance sheet and income statement metrics | **0** | Planned / Not Yet Ingested |
| `competitors` | Competitor pricing and financial benchmarks | **0** | Planned / Not Yet Ingested |
| `market_documents` | Economic and industry indicators | **0** | Planned / Not Yet Ingested |

---

## 9. Unstructured Data Inventory

| Entity / Metric | Verified Count | Storage Location | Notes |
| :--- | :---: | :--- | :--- |
| **Ingested Documents** | **1** | PostgreSQL `source_documents` | `DOC-WMT-SEC-10K-FY2024` (100 pages, format PDF) |
| **Document Chunks** | **14,549** | PostgreSQL `document_chunks` | Contiguous chunk indices: 0 to 14,548 |
| **Indexed Vector Points** | **14,549** | Qdrant `walmart_knowledge_base` | 768 dimensions, cosine distance |
| **Unique Content Hashes** | **12,987** | PostgreSQL `document_chunks.content_hash` | SHA-256 text hashes for deduplication |
| **Chunks with Reused Vectors** | **271** | PostgreSQL & Qdrant | Retrieved from existing Qdrant points |

---

## 10. Provenance Architecture

- **PostgreSQL Column Level:** `provenance_class` (`VARCHAR(32)`) is enforced on all 14 tables.
- **Qdrant Vector Level:** `provenance_class` is stored in the point payload and indexed for metadata filtering.
- **Retrieval Service Level:** `KnowledgeBaseRetrievalService._execute_retrieval()` defaults to `provenance_class="REAL_PUBLIC_DATA"`.
- **Display Level:** `format_citation()` renders:
  `[Walmart FY2024 Annual Report (Form 10-K) (WMT-SEC-10K-FY2024), p. 3 — REAL_PUBLIC_DATA]`

---

## 11. Synthetic Data Assessment

### Audit Question: "Was synthetic data used?"

### Exact Finding:
# **NO SYNTHETIC DATA IS CURRENTLY INGESTED.**

- **Quantification:**
  - Total synthetic source records: **0**
  - Total synthetic document chunks: **0**
  - Total synthetic vector points: **0**
- **Verification Basis:**
  PostgreSQL query `SELECT count(*) FROM document_chunks WHERE provenance_class = 'SYNTHETIC_DATA'` returns **0**.
  All 14,549 chunks are classified as `REAL_PUBLIC_DATA` originating from the official SEC filing.
- **Fencing Policy:** `MockEmbeddingProvider` is restricted to automated unit test suites (`backend/tests/`). Production pipeline execution requires genuine `GeminiEmbeddingProvider` credentials and refuses to substitute mock data.

---

## 12. Derived Data Assessment

- **Current Ingested Derived Rows:** **0**.
- **Implementation Status:** Mathematical algorithms for wide-to-long unpivoting of M5 time series (`d_1..d_1941`) are implemented in [`backend/app/ingestion/processors/structured.py`](file:///C:/InsightEngine/backend/app/ingestion/processors/structured.py) and validated via `tests/test_processors.py`.
- **Lineage Guarantee:** When derived tables are populated, every row will record `provenance_class = "DERIVED_DATA"` and retain a foreign key reference to its parent source record.

---

## 13. Simulation Assumptions Separation

- **Isolation Guarantee:** InsightEngine project rules mandate that simulations create an isolated hypothetical state without altering the underlying dataset.
- **Current State:** Zero simulation assumptions are stored in the knowledge base.
- **Forward Design:** In Phase 4, scenario parameters (e.g. price elasticity adjustments, category expansions) will execute in sandboxed memory spaces and will never be committed to `sources`, `source_documents`, `document_chunks`, or the production Qdrant collection.

---

## 14. Embedding Inventory

| Parameter | Verified Configuration | Validation Evidence |
| :--- | :--- | :--- |
| **Provider** | `gemini` (`GeminiEmbeddingProvider`) | `app.services.embeddings` |
| **Model** | `gemini-embedding-2` | Google Gemini REST API endpoint verified |
| **Vector Dimension** | `768` floats | Verified on collection and point vectors |
| **Distance Metric** | `Cosine` | Verified via Qdrant collection info |
| **Batch Size** | `20` chunks | Configurable via `EMBEDDING_BATCH_SIZE` |
| **Retry Policy** | Exponential backoff (max 3 retries, 1.0s base) | Retries 429/5xx, fails fast on auth errors |
| **Key Redaction** | `[REDACTED]` | Automatic masking of `GEMINI_API_KEY` |

---

## 15. Deduplication and Reuse Evidence

During the Walmart 10-K ingestion run, the pipeline executed three layers of deduplication:

1. **Pre-API Skip (Persisted Chunks):**
   10,020 chunks previously stored in PostgreSQL were detected via `_classify_and_filter_chunks()` and skipped upfront.
2. **Cross-Document Vector Reuse:**
   271 chunks matched existing `content_hash` entries in PostgreSQL. Their 768-d vectors were retrieved directly from Qdrant via `VectorStoreService.get_vectors_by_chunk_ids()`, avoiding Gemini API calls.
3. **Intra-Batch Deduplication:**
   279 duplicate text passages within batches were mapped to a single hash in `distinct_texts_to_embed`, embedding the text once and sharing the vector across all duplicate chunks.
4. **Total API Call Reduction:** **10,570 API chunk embeddings eliminated!**

---

## 16. Ingestion Runs

The `ingestion_runs` table records all ingestion operations for auditability:

```text
Run ID:            RUN-WMT-SEC-10K-FY2024-1789020414-87b768
Source ID:         WMT-SEC-10K-FY2024
Status:            COMPLETED
Records Processed: 14,549 chunks
Chunks Created:    4,529 chunks
Started At:        2026-09-10 11:36:50.488395+05:30
Completed At:      2026-09-10 11:43:41.508248+05:30
Error Message:     None
```

---

## 17. Retrieval Verification

Semantic vector retrieval was live-verified using the production query:
`"What was Walmart total revenue for fiscal year 2024 in US dollars?"`

- **Live CEO Retrieval (`retrieve_for_ceo`):**
  - Domain: `company`
  - Returned: 5 relevant chunks (Top score: **0.7599**, Chunk ID: `DOC-WMT-SEC-10K-FY2024-chk-0004`, Page 3).
- **Live Finance Retrieval (`retrieve_for_finance`):**
  - Domains: `["finance", "company", "sales"]`
  - Returned: 5 relevant chunks (Top score: **0.7599**, Chunk ID: `DOC-WMT-SEC-10K-FY2024-chk-0004`, Page 3).
- **Domain Isolation:**
  - Market (`market`), Customer (`customers`), and Competitor (`competitors`) queries correctly filter out company-domain chunks.
- **Zero Re-embedding:** Document chunks are never re-embedded during retrieval; only the query text generates an embedding.

---

## 18. API Verification

The FastAPI administrative and inspection routes were live-verified with active database connectivity:

| API Route | HTTP Method | Response Summary | Verified Status |
| :--- | :---: | :--- | :---: |
| `/api/knowledge/sources` | `GET` | Returns 10 catalogued sources with approval & provenance status. | **PASS (200 OK)** |
| `/api/knowledge/documents` | `GET` | Returns 1 ingested document (`DOC-WMT-SEC-10K-FY2024`, 100 pages). | **PASS (200 OK)** |
| `/api/knowledge/stats` | `GET` | Returns: `total_sources: 10`, `total_documents: 1`, `total_chunks: 14549`, `embedding_model: gemini-embedding-2`, `dimension: 768`. | **PASS (200 OK)** |
| `/api/knowledge/retrieve` | `POST` | Executes role-filtered vector search with provenance citations. | **PASS (200 OK)** |
| `/api/health` | `GET` | Returns service health status. | **PASS (200 OK)** |

---

## 19. Data Integrity Verification

- **Raw File Verification:** `data/raw/company/walmartannualreport2024.pdf` size: `115,005,476` bytes.
- **Checksum Verification:** SHA-256 `2e044aa4fba9a18586b3de4e6b7e2281c4ed99a1ee09bb44179be8df5a18994c` matches `SourceDocument.raw_file_sha256` exactly.
- **Relational Integrity:** Foreign key relationship from `document_chunks.document_id` to `source_documents.document_id` is 100% satisfied.
- **Chunk Index Continuity:** Chunk indices span continuously from `0` to `14,548` with zero gaps.

---

## 20. Security & Secret Handling

- **Zero Exposed Keys:** `GEMINI_API_KEY` is loaded from the environment and is never committed to git, written to logs, or exposed in API responses.
- **Redaction Utility:** `sanitize_secret()` replaces API keys and authorization tokens with `[REDACTED]`.
- **SQL Injection Safeguards:** All database operations utilize SQLAlchemy ORM parameterized queries.
- **CORS & Headers:** FastAPI backend enforces CORS origin restrictions and security headers.

---

## 21. Known Limitations

1. **Structured Data Tables:** Relational tables for M5 sales, products, and reviews are designed and tested, but currently contain 0 populated rows pending formal terms review and download of the M5 competition dataset.
2. **Linear PDF Text Extraction:** SEC financial statement tables contain complex column layouts; standard pypdf parses text sequentially.
3. **Retrieval Scope:** Retrieval returns context passages with provenance citations; it does not synthesize answers or calculate mathematical totals. Deterministic arithmetic calculations are reserved for Phase 3 specialist agents.

---

## 22. Component Status Summary

| Component | Status | Verified Evidence |
| :--- | :---: | :--- |
| **PostgreSQL** | **PASS** | Connected; 1 source, 1 document, 14,549 chunks, 1 completed ingestion run. |
| **Qdrant** | **PASS** | Connected; collection `walmart_knowledge_base`, 14,549 points, 768-d cosine vectors. |
| **Walmart 10-K** | **PASS** | Ingested; 100 pages, 14,549 chunks, SHA-256 checksum verified intact. |
| **Embeddings** | **PASS** | Production `gemini-embedding-2`, 768 dimensions, batched embedding verified. |
| **Provenance** | **PASS** | 100% `REAL_PUBLIC_DATA`; zero synthetic data; citation format verified. |
| **Retrieval** | **PASS** | CEO and Finance live retrieval verified; role filtering operational. |
| **Knowledge Base APIs** | **PASS** | `/sources`, `/documents`, `/stats`, `/retrieve` all returning live data (200 OK). |

---

## 23. Final Knowledge Base Status

# PASS — KNOWLEDGE BASE SUCCESSFULLY CREATED AND VERIFIED

The InsightEngine Unified Walmart Knowledge Base is fully created, populated with verified real public data from Walmart Inc.'s SEC Form 10-K, indexed in Qdrant with production Gemini embeddings, and accessible via role-oriented retrieval views.
