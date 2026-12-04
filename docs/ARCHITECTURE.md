# Proposed Architecture

## Architectural principles

- One shared Walmart Enterprise Knowledge Base, with specialized views/retrieval rather than agent-owned databases.
- Evidence-first: source lineage travels from raw input to report claim.
- Deterministic services own arithmetic and simulation calculations; LLMs do not calculate financial figures.
- Agents reason and summarize within bounded roles, but cannot execute external business actions.
- Simulation is isolated, immutable with respect to source data, and explicitly hypothetical.

## Logical system

```text
Next.js web application
        │ authenticated API requests
        ▼
FastAPI application ──► PostgreSQL (users, RBAC, sources, structured facts,
        │                provenance, agent runs, reports, scenarios, audit logs)
        │
        ├──► Redis (rate limits, cache, background-job coordination when needed)
        ├──► Ingestion pipeline ──► Raw source storage + processing/cleaning
        │                              │
        │                              ├──► PostgreSQL canonical records
        │                              └──► Qdrant vectors + source metadata
        │
        ├──► LangGraph orchestration
        │       ├── CEO Planning Agent
        │       ├── Market Intelligence Agent
        │       ├── Customer Behavior Agent
        │       ├── Competitor Intelligence Agent
        │       ├── Finance Analysis Agent ──► deterministic calculation service
        │       └── Recommendation Agent
        │
        └──► Simulation service ──► isolated scenario state + deterministic rules
                                         │
                                         └──► qualitative agent review
```

## Data flow

```text
Approved public source
 → immutable raw capture + source catalogue
 → validation / virus-safe document handling / parsing / cleaning
 → canonical structured data in PostgreSQL
 → provenance-aware chunks and embeddings in Qdrant
 → authorized role-specific retrieval from the shared knowledge base
 → agent findings with evidence, assumptions, limitations, and status
 → deterministic finance/simulation results where applicable
 → Recommendation Agent synthesis
 → versioned Executive Decision Report + audit event
```

## Main components

### Frontend (`frontend/`)

Next.js/React/TypeScript UI for authentication, scenario submission, evidence/report review, simulation comparison, and audit-aware administration. Tailwind CSS and Shadcn/UI provide the component system; Recharts or Apache ECharts visualizes cited structured outputs. The frontend does not perform authoritative financial or simulation calculations.

### Backend (`backend/`)

FastAPI exposes authenticated APIs, enforces authorization and request validation, runs ingestion and orchestration jobs, coordinates persistence, and renders safe report DTOs. It contains deterministic calculation and simulation modules, source/provenance services, and provider-agnostic AI adapters.

### PostgreSQL

Canonical store divided into two strictly isolated tiers:
- **Tier A (Domain Tables):** `products`, `stores`, `sales`, `prices`, `calendar_events`, `reviews`, `financial_metrics`, `competitors`, `market_documents`.
- **Tier B (Knowledge-Base Infrastructure Tables):** `sources`, `source_documents`, `document_chunks`, `provenance_records`, `ingestion_runs`.

Structured numerical sales time-series (such as M5) reside exclusively in PostgreSQL tables, never as bulk embeddings in Qdrant.

### Qdrant

Semantic vector index for approved document chunks (10-K disclosures, annual report narratives, market analyses, review texts, and ESG summaries). Operates under a single collection: `walmart_knowledge_base`.
- **Embedding Provider:** Configurable provider abstraction. Defaults to Google Gemini API using `text-embedding-004` (768-dimensional vectors).
- **Test Provider:** An isolated `MockEmbeddingProvider` generates deterministic vectors strictly for offline unit/integration test suites.
- **Payload Metadata:** Every point carries `source_id`, `document_id`, `chunk_id`, `page_number`, `provenance_class`, `domain`, `title`, and `source_url`.
- **Role-Oriented Filtering:** Specialized retrieval methods (`retrieve_for_ceo`, `retrieve_for_market`, `retrieve_for_customer`, `retrieve_for_competitor`, `retrieve_for_finance`) query this single collection using role-targeted metadata domain filters.


### Agent orchestration

LangGraph represents bounded workflow state: validated request, plan, assigned agents, retrieval references, findings, failures/timeouts, deterministic outputs, conflicts, and report-ready synthesis. LangChain may provide retrievers, prompt templates, and provider adapters. The LLM provider remains configurable behind an interface.

### Deterministic computation and simulation

Versioned Python routines calculate margins, deltas, totals, sensitivity tables, and scenario outputs using explicitly recorded inputs. Simulation operates on a read-only baseline plus a scenario overlay; it never writes into source/canonical business-data tables or calls real-world execution tools.

## Agent interaction contract

All specialist results use a typed schema conceptually containing: `run_id`, `agent`, `status`, `scope`, `findings`, `evidence_ids`, `provenance_classes`, `assumptions`, `limitations`, `confidence_inputs`, `calculation_ids`, and `errors/warnings`. The CEO agent controls dependency order and completion. The Recommendation Agent receives only structured findings and approved evidence, then produces concise report-facing rationale rather than hidden reasoning traces.

## Retrieval policy

1. Enforce user/organization authorization before retrieval.
2. Apply role/task metadata filters before semantic ranking.
3. Retrieve source chunks plus canonical source metadata and dates.
4. Prefer authoritative and relevant public sources; flag stale, incomplete, conflicting, derived, synthetic, and assumed material.
5. Require citations in agent outputs; insufficient evidence produces a limitation, not an invented conclusion.

## Deployment boundary (future)

This documentation defines components only. No cloud deployment is created in this phase. Any future deployment must use TLS, managed secret storage, private service connectivity, backups, observability, and least-privilege service accounts.
