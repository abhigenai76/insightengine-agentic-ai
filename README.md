# InsightEngine

**An Enterprise Decision Intelligence Platform Using Agentic AI and Retrieval-Augmented Generation (RAG)**

InsightEngine (implementing the **StrategOS AI** decision-support context) is a full-stack enterprise decision intelligence platform built with **FastAPI**, **Next.js**, **LangGraph**, **PostgreSQL**, and **Qdrant**. It transforms complex executive strategic questions into structured, evidence-grounded analyses, isolated what-if simulations, multi-criteria strategic recommendations, and auditable 20-section PDF executive decision briefs.

> **Decision-Support Only:** InsightEngine strictly provides analytical decision support for human executives. It does not execute external business actions, modify corporate systems, or fabricate financial projections where empirical disclosures are unavailable.

---

## Table of Contents

- [A. Project Overview](#a-project-overview)
- [B. Problem Statement](#b-problem-statement)
- [C. Proposed Solution](#c-proposed-solution)
- [D. Key Features](#d-key-features)
- [E. System Architecture](#e-system-architecture)
- [F. Six-Agent Architecture](#f-six-agent-architecture)
- [G. Technology Stack](#g-technology-stack)
- [H. Dataset and Knowledge Base](#h-dataset-and-knowledge-base)
- [I. Knowledge Base Explorer](#i-knowledge-base-explorer)
- [J. Project Directory Structure](#j-project-directory-structure)
- [K. Prerequisites](#k-prerequisites)
- [L. Installation and Setup](#l-installation-and-setup)
- [M. Running the Application](#m-running-the-application)
- [N. Testing](#n-testing)
- [O. Data and Generated Artifacts Policy](#o-data-and-generated-artifacts-policy)
- [P. Security](#p-security)
- [Q. Limitations and Future Scope](#q-limitations-and-future-scope)
- [R. Screenshots and Demonstration](#r-screenshots-and-demonstration)
- [Additional Documentation](#additional-documentation)

---

## A. Project Overview

Modern enterprise decisions—such as capital allocation across electric vehicle segments or defending retail operating margins—require synthesizing high-volume regulatory filings, vehicle/product specifications, unit sales disclosures, customer-reported safety/quality records, and competitor benchmarks. InsightEngine unifies structured relational records in **PostgreSQL** and semantic document embeddings in **Qdrant** under strict provenance governance, orchestrating six specialized AI agents via **LangGraph** to produce traceable, human-reviewable strategic reports.

The platform currently supports two strictly isolated business domains:
1. **Automotive BEV (`automotive_bev`):** Centered on Ford Motor Company's EV portfolio (Mustang Mach-E, F-150 Lightning, E-Transit) benchmarked against Tesla (Model Y) and Rivian (R1T, EDV 700) using CY2023/FY2023 public filings and federal datasets.
2. **Walmart Retail (`walmart_us`):** Centered on Walmart Inc. consolidated public financial disclosures (FY2024 Form 10-K).

---

## B. Problem Statement

Conventional strategic business analysis faces four structural bottlenecks:
1. **Fragmented Evidence Across Modalities:** Critical facts are scattered across unstructured narrative disclosures (SEC Form 10-K/8-K filings, press releases) and structured tables (unit sales, EPA certifications, NHTSA complaints and recalls, audited segment financials).
2. **Unverifiable AI Arithmetic & Hallucinations:** General-purpose LLM chats frequently invent market share percentages, fabricate vehicle-level margins, or compute inconsistent financial ratios without audit lineage.
3. **Lack of Provenance & Temporal Discipline:** Analysts and AI models often conflate observed historical facts, derived ratios, hypothetical assumptions, and post-period retrospective events.
4. **Cross-Domain Contamination:** Multi-domain AI tools risk leaking context or passages from one industry/dataset into another if vector collections and relational queries are not strictly isolated.

---

## C. Proposed Solution

InsightEngine addresses these challenges by combining:
- **FastAPI Backend:** Typed REST API with Pydantic v2 validation, RBAC dependency injection, and deterministic backend arithmetic.
- **Next.js Frontend:** App Router web workspace (TypeScript + Tailwind CSS) for decision submission, agent trace inspection, simulation comparison, Knowledge Base exploration, and report viewing.
- **PostgreSQL:** Authoritative relational store for users, provenance metadata, structured automotive/retail metrics, decision execution traces, simulations, recommendations, and reports.
- **Qdrant:** Vector store housing 768-dimensional Cosine embeddings partitioned into domain-isolated collections (`automotive_knowledge_base` and `walmart_knowledge_base`).
- **Gemini Embeddings & LLM Integration:** Configurable `gemini-embedding-2` (768-dim) for semantic retrieval and `gemini-2.5-flash` (with deterministic `MockLLMAdapter` for offline testing).
- **Retrieval-Augmented Generation (RAG):** Role-oriented, domain-filtered passage retrieval preserving document IDs, source IDs, page numbers, and provenance tags.
- **LangGraph Six-Agent Orchestration:** Coordinated Fan-Out/Fan-In DAG across CEO Planning, Market Intelligence, Customer Behavior, Competitor Intelligence, Finance Analysis, and Recommendation synthesis.
- **Deterministic Financial & Simulation Engine:** Pure Python arithmetic for operating margins, free cash flow, scenario deltas, and multi-criteria scoring—never LLM arithmetic.
- **20-Section PDF Reporting:** Deterministic ReportLab PDF generation with full citation traceability, explicit missing-data disclosures, and zero private chain-of-thought exposure.

---

## D. Key Features

- **Business Decision Creation & Lifecycle Tracking:** Submit strategic questions with objectives, constraints, target options, domain scope (`automotive_bev` or `walmart_us`), and selectable specialist agents (`POST /api/decisions`, `GET /api/decisions`).
- **Six-Agent Orchestration:** Parallel specialist execution coordinated by LangGraph with per-agent execution status (`COMPLETED`, `INSUFFICIENT_EVIDENCE`, `SKIPPED`, `FAILED`) persisted to PostgreSQL.
- **Domain-Specific RAG Retrieval:** Isolated retrieval pipelines (`automotive_knowledge_base` vs. `walmart_knowledge_base`) with explicit cross-domain fallback rejection guards.
- **Structured Dataset Access:** Read-only querying of normalized automotive models, EPA configurations, NCAP safety ratings, NHTSA complaints/recalls, unit sales, and company/segment financial disclosures.
- **Evidence & Citation Traceability:** Every factual claim links back to canonical `source_id`, `document_id`, `chunk_id`, and `page_number` with provenance tags (`REAL_PUBLIC_DATA`, `DERIVED_DATA`, `SYNTHETIC_DATA`, `SIMULATION_ASSUMPTION`).
- **Unified Knowledge Base Explorer:** Interactive UI (`/knowledge-base`) providing Overview, Sources, Document Content, Structured Data, and Semantic Search tabs across both domains.
- **Strategic Recommendation Generation & Honest Score Withholding:** Deterministic multi-criteria synthesis (`POST /api/decisions/{id}/recommendation`). When public filings lack vehicle-level margins or elasticity curves (as in Automotive BEV), `composite_score` is stored as SQL `NULL` and surfaced as `WITHHELD` rather than inventing scores or displaying `0`.
- **Deterministic Financial Analysis & Sandboxed Simulation:** Python-computed consolidated vs. segment financial metrics and isolated what-if scenario evaluation (`/api/simulations`) that never mutates canonical knowledge base data.
- **20-Section Executive PDF Report Generation:** Versioned report assembly and downloadable PDF export (`/api/decisions/{id}/reports`, `/api/reports/{id}/pdf`) with path-traversal protection and secret/chain-of-thought redaction checks.
- **Authentication & RBAC:** Bcrypt password hashing with complexity enforcement, HS256 JWTs, dual HTTP-only cookie + Bearer token transport, and `USER` / `ADMIN` role enforcement.

---

## E. System Architecture

```mermaid
flowchart TB
    UI["Next.js 16 Frontend (App Router, TypeScript, Tailwind CSS)"]
    API["FastAPI Backend (/api/* — Auth, Decisions, Knowledge, Simulations, Recommendations, Reports)"]
    ROUTER["Domain & Retrieval Router (automotive_bev vs walmart_us)"]

    subgraph DataLayer["Unified Data & Vector Layer (Domain-Isolated)"]
        PG[("PostgreSQL 18\nStructured Metrics, Provenance,\nChunks Metadata, Decisions, Reports")]
        QD[("Qdrant Vector Store (768-dim Cosine)\n- automotive_knowledge_base\n- walmart_knowledge_base")]
    end

    subgraph AgentLayer["LangGraph Orchestration & Deterministic Services"]
        LG["Six-Agent Fan-Out / Fan-In Graph"]
        FIN["Deterministic Python Finance & Simulation Engine"]
        REC["Recommendation Synthesis & Score Availability Guard"]
    end

    PDF["ReportLab 20-Section PDF Generator (data/reports/)"]

    UI -->|"Authenticated REST (Cookies / Bearer JWT)"| API
    API --> ROUTER
    ROUTER -->|"Structured SQL Queries"| PG
    ROUTER -->|"Semantic Vector Search (gemini-embedding-2)"| QD
    API --> LG
    LG -->|"Structured Facts"| PG
    LG -->|"Cited Passages"| QD
    LG --> FIN
    LG --> REC
    REC -->|"Persisted Recommendations"| PG
    API --> PDF
```

---

## F. Six-Agent Architecture

The LangGraph workflow in [`backend/app/agents/graph.py`](backend/app/agents/graph.py) implements a **Fan-Out / Fan-In Directed Acyclic Graph (DAG)**—not a sequential chain:

```mermaid
flowchart LR
    START((START)) --> CEO["1. CEO Planning Agent"]
    CEO --> MKT["2. Market Intelligence Agent"]
    CEO --> CUST["3. Customer Behavior Agent"]
    CEO --> COMP["4. Competitor Intelligence Agent"]
    CEO --> FIN["5. Finance Analysis Agent"]
    MKT --> REC["6. Recommendation / Reconciliation Agent"]
    CUST --> REC
    COMP --> REC
    FIN --> REC
    REC --> END((END))
```

| # | Agent | Module | Primary Responsibility |
|---|---|---|---|
| 1 | **CEO Planning** | [`ceo_planning.py`](backend/app/agents/ceo_planning.py) | Decomposes the executive question into targeted sub-questions, focus areas, and analytical scope. |
| 2 | **Market Intelligence** | [`market.py`](backend/app/agents/market.py) | Evaluates CY2023 sales volumes, EPA range/efficiency specs, and market context; returns `INSUFFICIENT_EVIDENCE` when datasets are absent. |
| 3 | **Customer Behavior** | [`customer.py`](backend/app/agents/customer.py) | Analyzes NHTSA consumer complaints, safety recalls, and NCAP 5-Star ratings while enforcing temporal brackets (`CY2023_HISTORICAL` vs. `RETROSPECTIVE_LIFECYCLE`) and distinguishing `Not Rated` from `NULL`. |
| 4 | **Competitor Intelligence** | [`competitor.py`](backend/app/agents/competitor.py) | Evaluates segment pairings (Mach-E vs. Model Y, F-150 Lightning vs. R1T, E-Transit vs. EDV 700), explicitly preserving U.S. domestic vs. global delivery scope differences. |
| 5 | **Finance Analysis** | [`finance.py`](backend/app/agents/finance.py) | Separates SEC disclosure extraction from deterministic Python arithmetic (operating margins, derived free cash flow = OCF − CapEx, segment shares). |
| 6 | **Recommendation** | [`recommendation.py`](backend/app/agents/recommendation.py) | Reconciles specialist agreements, conflicts, and evidence gaps; executes multi-criteria evaluation and enforces `WITHHELD` status when empirical inputs do not justify a numerical score. |

---

## G. Technology Stack

| Layer | Technology | Verified Version / Config | Responsibility |
|---|---|---|---|
| **Frontend** | Next.js / React / TypeScript | Next.js `16.3.4`, React `19.2.8`, TS `5.x` | App Router UI, RBAC routing, Knowledge Base Explorer |
| **Styling & Icons** | Tailwind CSS / Lucide | `@tailwindcss/postcss` v4, `lucide-react` `^1.47.0` | Responsive enterprise UI styling |
| **Backend API** | FastAPI / Uvicorn / Pydantic | Python `3.14.2`, FastAPI `0.141.1`, Pydantic `2.13.5` | REST API, dependency injection, schema validation |
| **Agent Orchestration** | LangGraph / LangChain Core | `langgraph` `1.2.11`, `langchain-core` `1.6.3` | Fan-Out / Fan-In multi-agent state graph |
| **LLM & Embeddings** | Google GenAI (`google-genai`) | `gemini-2.5-flash`, `gemini-embedding-2` (768-dim) | Qualitative synthesis & dense semantic embeddings |
| **Relational DB** | PostgreSQL / SQLAlchemy / Alembic | PostgreSQL `18.6`, SQLAlchemy `2.0.52`, Alembic `1.19.2` | Canonical facts, provenance, decisions, simulations, reports |
| **Vector Store** | Qdrant (`qdrant-client`) | `qdrant-client` `1.19.0`, Qdrant `v1.19.x` (Cosine, 768-dim) | Domain-isolated semantic chunk retrieval |
| **PDF Generation** | ReportLab / `pypdf` | `reportlab` `4.5.1`, `pypdf` `6.18.0` | 20-section PDF report rendering & text extraction |
| **Security** | `bcrypt` / `PyJWT` | `bcrypt` `5.0.0`, `PyJWT` `2.13.0` | Salted password hashing & HS256 JWT auth |
| **Testing** | Pytest / TypeScript | `pytest` `8.4.2`, `pytest-asyncio` `0.26.0`, `tsc` | Backend isolated test suite & frontend typechecks |

---

## H. Dataset and Knowledge Base

### 1. Automotive BEV Domain (`automotive_bev`)

All automotive sources are catalogued in [`data/raw/automotive/manifest.json`](data/raw/automotive/manifest.json) with SHA-256 checksums and exact byte counts. **Sales and financial evidence is primarily historical CY2023 / FY2023 public disclosures—not live internal or real-time market data.**

| Dataset | Verified Baseline Count | Storage Layer |
|---|---:|---|
| Registered sources | 26 | PostgreSQL (`sources`) & `manifest.json` |
| Registered source documents | 26 | PostgreSQL (`source_documents`) |
| Narrative documents with chunks | 5 | PostgreSQL (`document_chunks`) & Qdrant |
| **PostgreSQL document chunks** | **4,037** | PostgreSQL (`4,015` finance + `22` sales) |
| **Qdrant vector points** | **4,037** | Qdrant (`automotive_knowledge_base`, 768-dim Cosine) |
| Vehicle models | 6 | PostgreSQL (`automotive_models`) |
| EPA configurations | 21 | PostgreSQL (`automotive_epa_configurations`) |
| NHTSA safety ratings | 6 | PostgreSQL (`automotive_safety_ratings`) |
| NHTSA consumer complaints | 1,611 | PostgreSQL (`automotive_complaints`: 646 CY2023 + 965 Retrospective) |
| NHTSA safety recalls | 36 | PostgreSQL (`automotive_recalls`: 11 CY2023 + 25 Retrospective) |
| Sales metrics | 22 | PostgreSQL (`automotive_sales_metrics`) |
| Financial metrics | 7 | PostgreSQL (`automotive_financial_metrics`) |

> **Note on Chunks vs. Structured Records:** Only the 5 narrative documents (Ford, Tesla, Rivian, and GM FY2023 Form 10-Ks + Ford Q4/CY2023 Sales Release) are chunked into `document_chunks` and embedded into Qdrant (`4,037` chunks). The 21 structured-only regulatory/8-K sources are ingested directly into normalized PostgreSQL tables with **zero fabricated chunks**.

#### Source Organizations, Temporal Policy & Provenance
- **Source Organizations:** U.S. SEC EDGAR (Ford, Tesla, Rivian, GM Form 10-K & 8-K filings), Ford Motor Company (Corporate Communications), U.S. EPA / DOE (`fueleconomy.gov`), and NHTSA (ODI Complaints, Safety Recalls, NCAP 5-Star Ratings).
- **Complaint & Recall Temporal Policy ([`POL-AUTO-TEMPORAL-PROVENANCE-V1`](docs/AUTOMOTIVE_TEMPORAL_AND_PROVENANCE_POLICY.md)):** NHTSA snapshots acquired in October 2026 include both CY2023 filings and post-2023 filings. Every record is tagged by `filing_date` / `report_received_date` as either `CY2023_HISTORICAL` (`<= 2023-12-31`) or `RETROSPECTIVE_LIFECYCLE` (`> 2023-12-31`). Voluntary NHTSA complaints are never treated as failure rates or satisfaction surveys.
- **Provenance Classes ([`data/provenance_schema.json`](data/provenance_schema.json)):** `REAL_PUBLIC_DATA`, `DERIVED_DATA`, `SYNTHETIC_DATA`, and `SIMULATION_ASSUMPTION`.

### 2. Walmart Retail Domain (`walmart_us`)

The original Walmart retail workflow is preserved separately under `industry = 'retail'`:
- **Source Document:** Walmart Inc. FY2024 Annual Report / Form 10-K (`WMT-SEC-10K-FY2024`, 100 pages).
- **PostgreSQL & Vector Baseline:** **14,549** verified document chunks (`domain = 'company'`, `industry = 'retail'`) indexed in the isolated `walmart_knowledge_base` Qdrant collection (768-dim Cosine).
- **Domain Isolation:** Retail retail-table rows (`sales`, `products`, `reviews`, `competitors`, `financial_metrics`) remain empty (`0` rows); Walmart Market, Customer, and Competitor agents intentionally return `INSUFFICIENT_EVIDENCE` when external retail datasets are absent rather than hallucinating.

---

## I. Knowledge Base Explorer

Available at `/knowledge-base` after authentication, the Unified Knowledge Base Explorer supports live switching between `automotive_bev` and `walmart_us` across five views:
1. **Overview:** Live PostgreSQL source/document/chunk/structured counts alongside Qdrant collection status (`HEALTHY` or graceful `UNAVAILABLE` fallback when Qdrant is offline).
2. **Sources:** Catalogued public sources, publisher attribution, provenance classification, and ingestion status.
3. **Document Content:** Paginated inspection of PostgreSQL `document_chunks` with token counts, page numbers, and `qdrant_point_id` alignment.
4. **Structured Data:** Direct inspection of the 7 normalized automotive relational tables (preserving `NULL` values and `Not Rated` safety statuses without converting them to zero).
5. **Semantic Search:** Real-time query embedding and top-$k$ Qdrant similarity search within the selected domain collection.

---

## J. Project Directory Structure

### Current Structure (with Planned Git Consolidation)

```text
InsightEngine/
├── AGENTS.md                         # Persistent governance, provenance, and safety rules
├── CONTRIBUTING.md                   # Team workflow, branching, PR checklist, setup guide
├── README.md                         # Project documentation (this file)
├── .env.example                      # Root environment template
├── .gitignore                        # Repository ignore configuration
│
├── backend/
│   ├── alembic/                      # Migrations 0001 through 0011
│   ├── app/
│   │   ├── agents/                   # LangGraph state graph, 6 agents, prompts, LLM adapters
│   │   ├── api/                      # FastAPI routers, auth dependencies, endpoints
│   │   ├── core/                     # Config, structured logging, bcrypt/JWT security
│   │   ├── db/                       # DeclarativeBase and PostgreSQL session factory
│   │   ├── ingestion/                # SourceRegistry, DocumentIngestionPipeline, processors
│   │   ├── models/                   # Retail, Automotive, Airline, Decision, Simulation, Rec, Report ORM
│   │   ├── reporting/                # 20-section ReportAssembler & ReportLab PDF generator
│   │   ├── schemas/                  # Pydantic v2 request/response schemas
│   │   ├── scripts/                  # Admin bootstrap CLI (create_admin.py)
│   │   ├── services/                 # AutomotiveDataService, Embeddings, VectorStore, Retrieval
│   │   ├── simulation/               # Deterministic scenario engine & validators
│   │   └── main.py                   # FastAPI application entrypoint
│   ├── scripts/                      # Ingestion, manifest verification, consistency audit CLIs
│   ├── tests/                        # 30 pytest unit and integration test modules
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
│
├── frontend/
│   ├── app/                          # 19 Next.js App Router pages & layouts
│   ├── components/                   # AppShell, AuthContext, ProtectedRoute, UI primitives
│   ├── lib/                          # Typed API client (api.ts) & TypeScript interfaces (types.ts)
│   ├── public/                       # Static assets
│   ├── next.config.ts
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── .env.example
│   └── README.md
│
├── data/
│   ├── provenance_schema.json        # Formal provenance class definitions
│   ├── source_catalog.csv            # Master public source catalogue
│   ├── knowledge_base/               # Catalog & provenance summaries
│   ├── processed/                    # Canonical table data dictionary
│   ├── raw/
│   │   ├── automotive/               # manifest.json + 26 verified raw files (16.69 MB)
│   │   ├── company/                  # Staging dir for Walmart FY2024 PDF (excluded from Git)
│   │   └── airline/                  # Staged local archive (excluded from Git)
│   ├── reports/                      # Local generated PDF artifacts (excluded from Git)
│   ├── qdrant_storage/               # Local Qdrant data directory (excluded from Git)
│   ├── qdrant_snapshots/             # Local Qdrant snapshots (excluded from Git)
│   └── README.md
│
└── docs/
    ├── ARCHITECTURE.md               # System design & component architecture
    ├── PROJECT_SPEC.md               # Project specification & non-goals
    ├── SECURITY.md                   # Security & AI safety architecture
    ├── TESTING_STRATEGY.md           # Verification strategy
    ├── AUTHENTICATION_AND_RBAC.md    # Auth & RBAC specification
    ├── AUTOMOTIVE_TEMPORAL_AND_PROVENANCE_POLICY.md
    ├── DATA_PROVENANCE_REPORT.md
    ├── DATA_SOURCES.md
    ├── FRONTEND_APPLICATION_ARCHITECTURE.md
    ├── IMPLEMENTATION_PLAN.md
    ├── reports/                      # Historical Phase 2–6 verification & hygiene reports
    └── archive/                      # Point-in-time Sep 2026 audits & Oct 2026 airline plan
```

> **Note:** An external backup of the pre-consolidation `frontend/` Git repository is stored outside the repository at `C:\InsightEngine_Backups\frontend_backup_20261202\`. Root Git consolidation is scheduled for the subsequent setup stage.

---

## K. Prerequisites

- **Python:** `3.11+` (verified on Python `3.14.2`)
- **Node.js & npm:** Node.js `22.x` (`v22.18.0` verified) and npm `10.x` (`10.9.3` verified)
- **PostgreSQL:** PostgreSQL `16+` (verified on PostgreSQL `18.6` on `localhost:5432`)
- **Qdrant:** Qdrant server `v1.19.x` on `http://localhost:6333` *(Note: Qdrant daemon is not started automatically by the app and must be running for live semantic search and live RAG ingestion)*
- **Google Gemini API Key:** Required for live `gemini-embedding-2` query/document embeddings and `gemini-2.5-flash` agent synthesis (unit tests use `MockLLMAdapter` and `MockEmbeddingProvider`)

---

## L. Installation and Setup

> **Existing Environment Caution:** If you are working on an already-provisioned workstation with populated PostgreSQL tables and `data/qdrant_storage/`, **do not** run `alembic downgrade`, drop tables, or overwrite existing Qdrant collections. The fresh installation steps below are for new contributor setups.

### 1. Backend Environment
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

### 2. Frontend Dependencies
```powershell
cd frontend
npm ci
```

### 3. Environment Variable Configuration
Copy the component templates and fill in local values (never commit `.env` or `.env.local`):

```powershell
# Backend
Copy-Item backend\.env.example backend\.env

# Frontend
Copy-Item frontend\.env.example frontend\.env.local
```

Key backend variables (`backend/.env`):
- `DATABASE_URL`: PostgreSQL DSN (e.g., `postgresql+psycopg://<user>:<password>@localhost:5432/insightengine`)
- `QDRANT_URL`: `http://localhost:6333`
- `QDRANT_COLLECTION_NAME`: `walmart_knowledge_base`
- `EMBEDDING_PROVIDER`: `gemini` (`EMBEDDING_MODEL=gemini-embedding-2`, `EMBEDDING_DIMENSION=768`)
- `GEMINI_API_KEY`: Your Gemini API key
- `JWT_SECRET`: Random string of at least 32 characters
- `BACKEND_CORS_ORIGINS`: `http://localhost:3000`

Key frontend variable (`frontend/.env.local`):
- `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`

### 4. PostgreSQL Setup & Database Migrations (Fresh Setup)
Create an empty PostgreSQL database named `insightengine`, then apply all migrations (`0001` through `0011`):

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

Optionally bootstrap an administrator account:
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.scripts.create_admin
```

### 5. Qdrant Setup & Data Ingestion (Fresh Setup Only)
Ensure Qdrant `v1.19.x` is running on port `6333` before ingesting vectors.
- **Automotive structured data & narrative RAG:** See [`data/README.md`](data/README.md) for the verified sequence (`verify_automotive_manifest.py`, `ingest_automotive_data.py`, `ingest_automotive_pilot.py`, `ingest_automotive_remaining.py`).
- **Walmart FY2024 Annual Report:** Download the public PDF per [`data/README.md`](data/README.md) and ingest via `backend/scripts/ingest_knowledge_base.py`.

---

## M. Running the Application

Start Qdrant and PostgreSQL, then run the backend and frontend in separate terminals:

**Terminal 1 — FastAPI Backend (`http://localhost:8000`):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Verify availability at `http://localhost:8000/api/health` (`{"status":"ok","service":"InsightEngine backend"}`) or `http://localhost:8000/docs`.

**Terminal 2 — Next.js Frontend (`http://localhost:3000`):**
```powershell
cd frontend
npm run dev
```

**Frontend Production Build (Windows Note):**
In Next.js 16 on Windows, default Turbopack builds may encounter a PostCSS child-process panic (`TurbopackInternalError`). Use the verified Webpack production build command:
```powershell
cd frontend
npx tsc --noEmit
npx next build --webpack
```

---

## N. Testing

### Backend Pytest Suite
Backend tests use `backend/tests/conftest.py` to isolate FastAPI dependencies onto an in-memory SQLite database and `MockLLMAdapter` (preventing accidental live LLM charges or PostgreSQL mutations).

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

**Known Environment Dependencies:**
- Most unit and API tests run completely offline. However, tests that exercise live Qdrant retrieval (`test_full_langgraph_workflow_execution`, `test_recommendation_creation`, `test_existing_walmart_scores_remain_unchanged`, `test_walmart_recommendation_preserves_deterministic_scoring_behavior`, `test_pdf_required_content_elements`) require a running Qdrant server on `localhost:6333`.
- Schema integrity tests (`test_automotive_schema.py`, `test_automotive_data.py`, `test_airline_schema.py`) inspect live PostgreSQL when `DATABASE_URL` is configured.

### Frontend Verification
```powershell
cd frontend
npx tsc --noEmit
npx next build --webpack
```

---

## O. Data and Generated Artifacts Policy

| Category | Location | Versioning / Distribution Policy |
|---|---|---|
| **Automotive Raw Sources (26 files + `manifest.json`, 16.69 MB)** | `data/raw/automotive/` | Tracked source dataset; preserve exact bytes and SHA-256 checksums. |
| **Catalog & Provenance Metadata** | `data/source_catalog.csv`, `data/provenance_schema.json`, `data/knowledge_base/`, `data/processed/data_dictionary.md` | Tracked metadata and schemas. |
| **Walmart FY2024 Annual Report PDF (109.68 MB)** | `data/raw/company/walmartannualreport2024.pdf` | Retained locally; excluded from standard Git due to GitHub's 100 MB limit (reproducible via [`data/README.md`](data/README.md)). |
| **Runtime Vector Storage & Snapshots (~2.69 GB)** | `data/qdrant_storage/`, `data/qdrant_snapshots/`, `data/qdrant/` | Local runtime state; never committed to Git. |
| **Generated PDF Reports** | `data/reports/*.pdf` | Generated at runtime and during test runs; excluded from Git. |
| **Secrets & Local Environments** | `backend/.env`, `frontend/.env.local`, `backend/.venv/`, `frontend/node_modules/`, `frontend/.next/` | Strictly excluded from Git. |

*(Note: Final root `.gitignore` and `.gitattributes` enforcement will be applied during the subsequent Git consolidation stage.)*

---

## P. Security

- **Password Handling:** Passwords require at least 8 characters including uppercase, lowercase, digits, and special characters, and are hashed with `bcrypt`.
- **JWT & Session Management:** Tokens use `HS256` with a mandatory `JWT_SECRET` of at least 32 characters (no hardcoded fallback secret). Tokens are transported via `HttpOnly` cookies (`insightengine_access_token`) or `Authorization: Bearer` headers.
- **Role-Based Access Control:** Client signup cannot self-assign `ADMIN` roles; admin routes require `require_admin`.
- **Input, Output & Secret Hygiene:** Parameterized SQLAlchemy queries, CORS origin allowlisting, path-traversal validation on PDF downloads, and zero logging or PDF rendering of secrets or private chain-of-thought.

See [`docs/SECURITY.md`](docs/SECURITY.md) and [`docs/AUTHENTICATION_AND_RBAC.md`](docs/AUTHENTICATION_AND_RBAC.md) for full details.

---

## Q. Limitations and Future Scope

1. **Historical Data Scope:** Automotive BEV sales and financial disclosures represent CY2023/FY2023 baselines, and Walmart disclosures represent FY2024 Form 10-K filings—not real-time internal telemetry.
2. **Voluntary Regulatory Complaints:** NHTSA ODI complaints are voluntary consumer submissions without verified fleet failure-rate denominators and cannot be interpreted as statistical defect rates or customer satisfaction surveys.
3. **Absent Vehicle-Level Margins:** Public SEC filings disclose Ford Model e segment totals (`-$4,701M` EBIT on `$5,897M` revenue) rather than individual vehicle contribution margins (Mach-E, F-150 Lightning, E-Transit).
4. **Withheld Numerical Composite Scores:** When required unit-economics or elasticity inputs are absent from public disclosures, the Recommendation Engine sets `composite_score = NULL` and `score_status = "WITHHELD"` rather than fabricating ratings.
5. **Qdrant Runtime Dependency:** Live semantic retrieval requires an active Qdrant daemon on `localhost:6333`; when offline, Knowledge Base Overview gracefully reports `UNAVAILABLE` and retrieval-dependent analyses degrade cleanly.
6. **Human Review Required:** All strategic outputs and PDF briefs are advisory decision support requiring executive review.

---

## R. Screenshots and Demonstration

*Placeholder section for verified application screenshots (to be captured from a running local instance with live Qdrant and PostgreSQL):*

- `[ ]` **Executive Dashboard** (`/dashboard`) — Domain overview, recent decisions, and system status
- `[ ]` **Decision Creation** (`/new-decision`) — Domain selection (`automotive_bev` / `walmart_us`), options, and agent selection
- `[ ]` **Six-Agent Analysis Trace** (`/analyses/[id]`) — Parallel specialist execution status, findings, and evidence citations
- `[ ]` **Unified Knowledge Base Explorer** (`/knowledge-base`) — Overview, Sources, Document Chunks, and Structured Data tables
- `[ ]` **Semantic Search** (`/knowledge-base` Search tab) — Domain-isolated vector retrieval with page & provenance badges
- `[ ]` **Recommendation Output** (`/recommendations`) — Multi-criteria comparison and `WITHHELD` / `AVAILABLE` score handling
- `[ ]` **Executive PDF Report** (`/reports/[id]` & exported PDF) — 20-section deterministic brief and citation audit trail.

---

## Additional Documentation

- [Architecture Specification](docs/ARCHITECTURE.md)
- [Project Specification](docs/PROJECT_SPEC.md)
- [Security Architecture](docs/SECURITY.md)
- [Authentication & RBAC](docs/AUTHENTICATION_AND_RBAC.md)
- [Automotive Temporal & Provenance Policy](docs/AUTOMOTIVE_TEMPORAL_AND_PROVENANCE_POLICY.md)
- [Frontend Architecture](docs/FRONTEND_APPLICATION_ARCHITECTURE.md)
- [Testing Strategy](docs/TESTING_STRATEGY.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Historical Phase Reports](docs/reports/) & [Historical Archive](docs/archive/)
