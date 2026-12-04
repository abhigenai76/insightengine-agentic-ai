# Implementation Plan

## Phase 0 — Foundation and decisions

**Milestones:** validate requirements; select development environment, LLM provider interface, PostgreSQL/Qdrant local setup approach, source licensing process, initial RBAC policy, and report/confidence schemas.

**Exit criteria:** approved architecture, data-provenance contract, security baseline, and development backlog. No datasets or application code are required in the documentation phase.

## Phase 1 — Repository and platform skeleton ✅ COMPLETED

**Completed:** 2026-09-07

**Milestones achieved:** initialized backend FastAPI and frontend Next.js projects; established configuration, `.env.example`, local service composition foundation, database session factory with `DeclarativeBase`, centralized structured logging, Qdrant/Redis configuration placeholders, audit-event model stub, and safe CORS.

**Verification results:**
- Backend: `pytest -v` → `1 passed` (Python 3.14.2, pytest 8.4.2)
- Frontend: `tsc --noEmit` → 0 errors
- Frontend: `npm run build` → exit 0, compiled in 18.7 s (Next.js 16.3.4, Turbopack)

**Exit criteria met:** authenticated role-aware empty application shell with no production secrets, passing baseline checks, and security headers configured.


## Phase 2 — Unified knowledge-base ingestion (Infrastructure & Pipeline Implemented)

**Milestones achieved:**
- Two-Tier database schema established (Tier A Domain: 9 tables; Tier B Infrastructure: 5 tables).
- Alembic database migration support added with initial migration (`0001_initial_kb`) and offline SQL verification.
- Controlled raw ingestion pipeline implemented (`SourceRegistry`) with SHA-256 integrity hashing and overwrite protection.
- Document and structured data normalizers implemented (`StructuredDataProcessor` with M5 wide-to-long normalization; `DocumentProcessor` with page tracking and semantic chunking).
- Gemini semantic embedding provider implemented (`GeminiEmbeddingProvider`, model `text-embedding-004`, 768 dim), with test mock provider (`MockEmbeddingProvider`) isolated for offline tests.
- Qdrant vector store service implemented (`VectorStoreService`) with dimension conflict verification and payload metadata.
- Shared role-oriented retrieval service implemented (`KnowledgeBaseRetrievalService`) with domain-specific views (`retrieve_for_ceo`, `retrieve_for_market`, `retrieve_for_customer`, `retrieve_for_competitor`, `retrieve_for_finance`).
- Knowledge Base administrative API implemented (`/api/knowledge/sources`, `/api/knowledge/documents`, `/api/knowledge/stats`, `/api/knowledge/retrieve`).
- Complete automated test suite: 22 passed across models, provenance, processors, embeddings, vector store, and API.
- Frontend non-regression confirmed: `tsc --noEmit` (0 errors), `npm run build` (exit 0).

**Live service verification status:**
- In-memory / unit-level verification: **Complete** (all 22 unit & integration tests pass).
- Live PostgreSQL daemon (port 5432) & Live Qdrant daemon (port 6333): Not currently active on localhost.
- Live Gemini API Key: Configured in settings; awaiting environment key placement for live cloud call.
- Manual file placement: Sources requiring manual terms acceptance (such as M5) remain staged pending user download.


## Phase 3 — Deterministic analytics and simulation foundation

**Milestones:** versioned business-calculation service; financial metric calculations; simulation baseline/overlay model; input validation; price, marketing-budget, and market/category expansion rule sets; comparison result schema.

**Exit criteria:** repeatable calculations and isolated scenario runs with explicit assumptions, test coverage, and no mutation of source data.

## Phase 4 — Agentic workflow

**Milestones:** LangGraph state model; configurable LLM adapter; CEO Planning Agent; role-specific retrieval; Market, Customer, Competitor, and Finance agents; structured schemas; timeouts/retries; evidence/conflict handling.

**Exit criteria:** an authorized scenario produces traceable specialist findings. Finance figures originate from deterministic calculations, not LLM arithmetic.

## Phase 5 — Recommendation and decision reporting

**Milestones:** Recommendation Agent; documented confidence methodology; Executive Decision Report renderer; source/assumption/limitation disclosures; strategy comparison; human review experience.

**Exit criteria:** reports contain all 14 required sections, citations, alternative strategies, risks, limitations, and no chain-of-thought.

## Phase 6 — Frontend experience

**Milestones:** authenticated scenario form; report/evidence views; simulation comparison UI; role-aware administration; accessible responsive UI; charts with data provenance labels.

**Exit criteria:** users can safely submit, monitor, and review decision workflows without bypassing backend validation.

## Phase 7 — Validation, hardening, and final-year delivery

**Milestones:** full test suite; RAG/agent evaluation; security testing; performance and usability review; final documentation; demo script using labelled data; deployment readiness assessment.

**Exit criteria:** reproducible demo, evidence-backed evaluation results, security review findings addressed or documented, and final project artifacts complete. Cloud deployment occurs only after explicit approval and is not part of this documentation task.

## Cross-phase constraints

- Preserve `backend/`, `data/`, and `frontend/` top-level structure.
- Do not implement traditional ML models listed as excluded in `AGENTS.md`.
- Do not download/fabricate datasets until source approval and ingestion work begin.
- Gate each phase on provenance, authorization, security, and tests rather than UI progress alone.
