# InsightEngine Backend

FastAPI Python backend for **InsightEngine** — *An Enterprise Decision Intelligence Platform Using Agentic AI and RAG*.

For overall system architecture, dataset baselines, and collaborator workflow, see the [Root README](../README.md) and [Contributing Guide](../CONTRIBUTING.md).

---

## Capabilities Implemented

- **Authentication & RBAC (`app/api/routes/auth.py`, `admin.py`, `core/security.py`):** Bcrypt salted password hashing, password strength validation, HS256 JWT issuance, dual `HttpOnly` cookie and `Authorization: Bearer` transport, and `USER` / `ADMIN` role guards.
- **Six-Agent LangGraph Orchestration (`app/agents/`):** Fan-Out / Fan-In StateGraph (`graph.py`) executing CEO Planning → parallel Market, Customer, Competitor, and Finance specialists → Recommendation reconciliation (`ceo_planning.py`, `market.py`, `customer.py`, `competitor.py`, `finance.py`, `recommendation.py`).
- **Dual-Path RAG & Structured Services (`app/services/`):**
  - `embeddings.py`: Google `gemini-embedding-2` (768-dim, batching, retry/backoff) + offline `MockEmbeddingProvider`.
  - `vector_store.py` & `retrieval.py`: Domain-isolated Qdrant retrieval across `automotive_knowledge_base` and `walmart_knowledge_base`.
  - `automotive_data.py`: Read-only access to the 7 normalized PostgreSQL automotive tables.
- **Deterministic Simulation & Finance (`app/simulation/`, `app/agents/finance.py`):** Pure Python arithmetic for margins, free cash flow, scenario deltas, and multi-criteria evaluation (zero LLM arithmetic).
- **20-Section PDF Reporting (`app/reporting/`):** Deterministic ReportLab executive report assembly, versioning, ownership enforcement, and path-traversal protection.
- **Controlled Ingestion (`app/ingestion/`):** Manifest/catalog verification, SHA-256 deduplication, and idempotent PostgreSQL + Qdrant indexing.

---

## Prerequisites & Local Setup

- Python `3.11+` (verified on Python `3.14.2`)
- PostgreSQL (`16+`, verified on PostgreSQL `18.6`)
- Qdrant (`v1.19.x` on `http://localhost:6333` for live vector search and ingestion)
- Google Gemini API key (`GEMINI_API_KEY`) for live embeddings and LLM synthesis

```powershell
cd backend

# 1. Create and activate virtual environment
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
py -m pip install -r requirements.txt

# 3. Copy environment template and configure secrets locally
Copy-Item .env.example .env

# 4. Start development server
py -m uvicorn app.main:app --reload --port 8000
```

Health check: `GET http://localhost:8000/api/health` → `{"status":"ok","service":"InsightEngine backend"}`.  
OpenAPI docs: `http://localhost:8000/docs`.

---

## Database & Migrations (Alembic)

Migrations `0001` through `0011` reside in `alembic/versions/`, ending at `0011_make_composite_score_nullable`. `alembic/env.py` loads `DATABASE_URL` from `app.core.config.settings`.

> **Caution:** On an existing populated database, do not run downgrades or resets unless intentionally rebuilding from scratch.

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

Bootstrap an administrator account interactively:
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.scripts.create_admin
```

---

## API Endpoints Overview

All routes are mounted under `/api` in `app/main.py`:

| Domain | Endpoints |
|---|---|
| **System** | `GET /api/health` |
| **Auth & Admin** | `POST /api/auth/signup`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/admin/verify` |
| **Decisions** | `POST /api/decisions`, `GET /api/decisions`, `GET /api/decisions/{decision_id}` |
| **Recommendations** | `POST /api/decisions/{decision_id}/recommendation`, `GET /api/decisions/{decision_id}/recommendation` |
| **Simulations** | `POST /api/simulations`, `GET /api/simulations`, `GET /api/simulations/{simulation_id}`, `POST /api/simulations/{simulation_id}/run`, `DELETE /api/simulations/{simulation_id}` |
| **Reports** | `POST /api/decisions/{decision_id}/reports`, `GET /api/decisions/{decision_id}/reports`, `GET /api/reports`, `GET /api/reports/{report_id}`, `GET /api/reports/{report_id}/pdf`, `DELETE /api/reports/{report_id}` |
| **Knowledge Base** | `GET /api/knowledge/sources`, `GET /api/knowledge/documents`, `GET /api/knowledge/documents/{document_id}/chunks`, `GET /api/knowledge/runs`, `GET /api/knowledge/stats`, `POST /api/knowledge/retrieve`, `GET /api/knowledge/overview`, `GET /api/knowledge/chunks`, `GET /api/knowledge/search` |
| **Automotive Data** | `GET /api/knowledge/automotive/models`, `/epa-configurations`, `/safety-ratings`, `/complaints`, `/recalls`, `/sales`, `/financials` |

---

## Testing

[`tests/conftest.py`](tests/conftest.py) automatically isolates FastAPI dependencies to an in-memory SQLite database and `MockLLMAdapter` so tests never mutate PostgreSQL or invoke live Gemini billing.

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

Notes:
- Tests that exercise live Qdrant retrieval require Qdrant running on `http://localhost:6333`.
- Schema reconciliation tests (`test_automotive_schema.py`, `test_automotive_data.py`, `test_airline_schema.py`) inspect live PostgreSQL when `DATABASE_URL` is present in the environment.

---

## Directory Layout

```text
backend/
├── alembic/                  # Migrations 0001..0011 and Alembic env.py
├── app/
│   ├── main.py               # FastAPI app, CORS, validation & error handlers
│   ├── agents/               # LangGraph graph, 6 agent nodes, prompts, LLM adapters
│   ├── api/                  # Router aggregator, auth deps, route modules
│   ├── core/                 # Settings, logging, bcrypt & JWT utilities
│   ├── db/                   # DeclarativeBase & SQLAlchemy session factory
│   ├── ingestion/            # SourceRegistry, pipeline, automotive & document processors
│   ├── models/               # ORM models (retail, automotive, airline, workflow)
│   ├── reporting/            # 20-section assembler & ReportLab PDF renderer
│   ├── schemas/              # Pydantic v2 schemas
│   ├── scripts/              # Admin bootstrap CLI (create_admin.py)
│   ├── services/             # Embeddings, Qdrant vector store, retrieval, automotive data
│   └── simulation/           # Deterministic scenario calculations & validators
├── scripts/                  # Ingestion, verification, consistency audit CLIs
├── tests/                    # 30 pytest test & fixture modules
├── alembic.ini
├── requirements.txt
└── .env.example
```
