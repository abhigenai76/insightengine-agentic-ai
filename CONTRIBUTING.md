# Contributing to InsightEngine

Thank you for contributing to **InsightEngine**. This guide establishes the collaboration workflow, code quality rules, environment configuration, and testing procedures for our four-person development team.

---

## 1. Repository & Branching Workflow

- **`main`** is the primary stable integration branch. Direct pushes or unreviewed commits to `main` should be avoided.
- Create short-lived, focused branches from an up-to-date `main` using these prefixes:
  - `feat/<area>-<description>` — new features or enhancements (e.g., `feat/frontend-report-filters`, `feat/backend-sim-validation`)
  - `fix/<area>-<description>` — bug fixes (e.g., `fix/rag-citation-paging`, `fix/ui-null-formatting`)
  - `docs/<description>` — documentation updates (e.g., `docs/update-api-examples`)

---

## 2. Pull Request (PR) & Review Workflow

1. **Create a feature branch** from `main`:
   ```powershell
   git checkout main
   git pull origin main
   git checkout -b feat/<area>-<description>
   ```
2. **Make focused changes** scoped cleanly to the task without unrelated refactors.
3. **Run relevant backend and frontend tests** (see [Testing Instructions](#5-testing-instructions)).
4. **Commit changes** with clear, imperative commit messages describing *what* changed and *why*.
5. **Push the branch** to the shared repository:
   ```powershell
   git push -u origin feat/<area>-<description>
   ```
6. **Open a Pull Request** targeting `main`, summarizing scope, test results, and any database/environment impacts.
7. **Request peer review:** We recommend at least **one peer approval** from another team member before merging. *(Note: Repository branch protection rules on GitHub should be configured separately by the repository administrator.)*
8. **Merge after approval and successful validation**, then delete the merged feature branch.

---

## 3. Code Quality & Domain Governance Rules

All contributors must adhere to the persistent rules in [`AGENTS.md`](AGENTS.md) and these engineering standards:

- **Keep changes focused:** Avoid mixing feature work, formatting churn, and unrelated file moves in the same PR.
- **Preserve existing APIs unless approved:** Do not rename or remove backend response fields consumed by [`frontend/lib/types.ts`](frontend/lib/types.ts) without updating both sides and coordinating with the team.
- **Never commit secrets or `.env` files:** Keep credentials solely in local `backend/.env` and `frontend/.env.local`. Update `.env.example` templates with placeholder values only when introducing new configuration keys.
- **Preserve source provenance:** Every dataset, metric, and agent claim must carry an accurate provenance class (`REAL_PUBLIC_DATA`, `DERIVED_DATA`, `SYNTHETIC_DATA`, or `SIMULATION_ASSUMPTION`). Never present historical, synthetic, or simulated values as live internal company data.
- **No LLM arithmetic:** All financial margins, free cash flow, scenario deltas, and multi-criteria scores must use deterministic Python backend calculations—never LLM-generated math.
- **Maintain strict domain isolation:** Keep `automotive_bev` (`automotive_knowledge_base`) and `walmart_us` (`walmart_knowledge_base`) isolated across API routing, Qdrant retrieval, and reporting.
- **Do not fabricate evidence or citations:** When empirical data is unavailable, surface `INSUFFICIENT_EVIDENCE` or `WITHHELD` scores (`NULL` in SQL) rather than inventing numbers or citations.
- **Preserve the six-agent workflow:** Retain the LangGraph Fan-Out/Fan-In architecture (`ceo_planning` → `market_intel`, `customer_behavior`, `competitor_intel`, `finance_analysis` → `reconciliation`) unless an architectural change is explicitly approved.
- **Preserve raw datasets:** Never modify or overwrite immutable files in `data/raw/automotive/` (verified by SHA-256 checks in `manifest.json`).

---

## 4. Environment Configuration & Setup

Backend and frontend maintain separate environment templates because their runtimes and secrets differ:

- **Backend ([`backend/.env.example`](backend/.env.example) → `backend/.env`):** Contains `DATABASE_URL`, `QDRANT_URL`, `GEMINI_API_KEY`, `JWT_SECRET` (minimum 32 chars), and `BACKEND_CORS_ORIGINS`. Loaded automatically by [`backend/app/core/config.py`](backend/app/core/config.py).
- **Frontend ([`frontend/.env.example`](frontend/.env.example) → `frontend/.env.local`):** Contains `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`. Never place secrets in `NEXT_PUBLIC_*` variables.
- **Root ([`.env.example`](.env.example)):** Reference summary of project environment variables.

For step-by-step setup instructions, see [Root README — Installation and Setup](README.md#l-installation-and-setup), [`backend/README.md`](backend/README.md), and [`frontend/README.md`](frontend/README.md).

---

## 5. Testing Instructions

Run verification checks before opening or approving any PR:

### Backend Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
- Uses an isolated in-memory SQLite database and `MockLLMAdapter` via [`backend/tests/conftest.py`](backend/tests/conftest.py).
- Note: Five integration/workflow tests query Qdrant at `http://localhost:6333`; ensure Qdrant is running when verifying end-to-end retrieval tests, or inspect targeted unit suites when running offline (e.g., `.\.venv\Scripts\pytest.exe tests/test_automotive_ingestion.py tests/test_auth.py tests/test_simulation.py`).

### Frontend Checks
```powershell
cd frontend
npx tsc --noEmit
npx next build --webpack
```
*(Use `--webpack` on Windows to avoid the Next.js 16 Turbopack PostCSS child-process issue.)*

---

## 6. Team Collaboration & Conflict Resolution

- **Sync frequently with `main`:** Rebase or merge `main` into your feature branch before requesting review to resolve conflicts locally.
- **Shared files requiring extra care:**
  - `backend/alembic/versions/` — Coordinate before creating new Alembic migrations so revision chains (`down_revision`) never branch or collide.
  - `frontend/lib/types.ts` & `frontend/lib/api.ts` — Coordinate schema/API additions to avoid merge conflicts.
  - `data/raw/automotive/manifest.json` & `data/source_catalog.csv` — Do not edit manually; validate with `backend/scripts/verify_automotive_manifest.py` and `backend/scripts/validate_source_catalog.py`.
- **Review responsibilities:** Reviewers verify correctness, test coverage, provenance compliance, absence of secrets, and zero unintended cross-domain side effects.
