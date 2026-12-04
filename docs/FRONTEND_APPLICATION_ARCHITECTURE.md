# InsightEngine — Frontend Application Architecture

## 1. Overview & Visual Identity

The **InsightEngine** frontend has been elevated from an initial static landing page into a unified, high-performance, enterprise B2B SaaS decision-intelligence platform. It implements modern enterprise design principles (dark zinc palette, curated indigo/emerald accents, micro-animations, structured information hierarchies, responsive sidebars, top navigation bars, and explicit data provenance indicators).

## 2. Core Architectural Principles & Guardrails

1. **Strict Provenance Integrity**:
   - Every metric, chunk, and document carries an explicit provenance tag (`REAL_PUBLIC_DATA`, `DERIVED_DATA`, `SYNTHETIC_DATA`, or `SIMULATION_ASSUMPTION`).
   - No mock or fabricated intelligence is displayed anywhere across the platform.

2. **Zero Fabricated Administrative / Business Data**:
   - Areas without live backend APIs (such as `/admin/users`, multi-agent execution channels, simulation calculators, and recommendation synthesizers) clearly display:
     - `"User management backend integration pending"`
     - `"Backend integration pending"`
     - `"Phase 3 LangGraph multi-agent execution pending"`
     - `"Phase 4 deterministic simulation pending"`
   - Controls are disabled and informative empty states are provided without inventing fake users, fake counts, fake activity timestamps, or fake business numbers.

3. **Live Backend Integration**:
   - All live endpoints exposed by FastAPI are dynamically consumed with HTTP-only cookie credentials (`credentials: 'include'`):
     - `GET /api/health`
     - `GET /api/auth/me`
     - `POST /api/auth/login`
     - `POST /api/auth/signup`
     - `POST /api/auth/logout`
     - `GET /api/admin/verify`
     - `GET /api/knowledge/stats`
     - `GET /api/knowledge/sources`
     - `GET /api/knowledge/documents`
     - `GET /api/knowledge/documents/{id}/chunks`
     - `GET /api/knowledge/runs`
     - `POST /api/knowledge/retrieve`

4. **Zero-Regression Mandate**:
   - Completely preserves authentication, AuthContext, login/signup/logout, USER/ADMIN RBAC, Knowledge Base Explorer (`/knowledge-base`), PostgreSQL schemas, Qdrant vectors, and Gemini text-embedding-004 configs.

---

## 3. Route Map & Page Inventory

| Route | Page Name | Status | Backend Integration |
|---|---|---|---|
| `/` | Enterprise Landing Page | **Operational** | Live HealthBadge & UserNav |
| `/dashboard` | Decision Intelligence Cockpit | **Operational** | Live KB Stats API + Pending Agent/Decision States |
| `/new-decision` | Decision Wizard (5 Steps) | **Operational** | Workflow UI + Phase 3 Pending Notice (Disabled Submit) |
| `/analyses` | Analysis Hub | **Operational** | Agent Charter Specs + Pending Workstream State |
| `/analyses/[id]` | Analysis Detail View | **Operational** | Dynamic route + Clean Pending Workspace |
| `/recommendations` | Recommendation Engine | **Operational** | 4-Factor Confidence Scoring Spec + Pending State |
| `/simulation` | What-If Simulation Sandbox | **Operational** | Interactive Parameters + Strict Provenance Labeling |
| `/reports` | Executive Decision Reports | **Operational** | 14-Section Architecture Reference + Pending State |
| `/reports/[id]` | Executive Report Viewer | **Operational** | Dynamic route + Clean Pending Reader |
| `/profile` | Executive User Profile | **Operational** | Live AuthContext (`/api/auth/me`) Session Data |
| `/settings` | System Settings & Governance | **Operational** | Live Configuration & Provenance Rules Display |
| `/knowledge-base` | Knowledge Base Explorer | **Operational** | Live Documents, Chunks, Runs, Stats & Semantic Search |
| `/login` | User & Admin Login | **Operational** | Live `/api/auth/login` with HTTP-only cookie |
| `/signup` | Enterprise Registration | **Operational** | Live `/api/auth/signup` |
| `/admin` | Admin Overview Portal | **Operational** | Live `/api/admin/verify` & `/api/knowledge/stats` |
| `/admin/users` | User Directory & RBAC | **Operational** | Honest Empty State: "User management backend integration pending" |
| `/admin/knowledge` | Knowledge Sources Admin | **Operational** | Live `/api/knowledge/sources` Table |
| `/admin/ingestion` | Ingestion Pipeline Runs | **Operational** | Live `/api/knowledge/runs` Table |
| `/admin/system` | System & Vector Cluster | **Operational** | Live Database & Cluster Topology |
| `/admin/audit` | Audit Trail Ledger | **Operational** | Live Tamper-Evident Run Logs |

---

## 4. Reusable UI Component Library

Located under `frontend/components/`:
- **`AppShell.tsx`**: Enterprise navigation layout featuring a responsive collapsible sidebar, brand identity header, topbar with path breadcrumb, `HealthBadge`, and `UserNav`.
- **`AuthContext.tsx`**: Context provider managing JWT authentication state, role verification, and login/logout flows.
- **`UserNav.tsx`**: Profile dropdown with current user role badge, quick links to profile/settings/admin, and logout button.
- **`HealthBadge.tsx`**: Real-time polling indicator of FastAPI backend health.

Located under `frontend/components/ui/`:
- **`PageHeader.tsx`**: Consistent header with category badge, title, subtitle, and action buttons.
- **`StatCard.tsx`**: Metric card supporting loading skeleton, provenance tag, and badge variants.
- **`StatusBadge.tsx`**: Visual status indicator supporting 12+ statuses (`COMPLETED`, `VERIFIED`, `OPERATIONAL`, `PENDING`, `ADMIN`, etc.).
- **`PendingBanner.tsx`**: Standardized enterprise banner for upcoming roadmap features, preventing user confusion.
- **`EmptyState.tsx`**: Polished empty-state container with icon, title, description, and action CTA.

---

## 5. Verification & Test Results

- **Frontend Compilation**: `npm run build` completed successfully (Exit Code 0). All 21 routes prerendered / compiled with zero TypeScript or syntax errors.
- **Backend Test Suite**: `pytest tests/ -v` executed via `c:\InsightEngine\backend\.venv\Scripts\python.exe`.
  - **Result**: `53 passed, 4 warnings in 9.65s` (100% pass rate, zero regressions).
