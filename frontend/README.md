# InsightEngine Frontend

Next.js (App Router), React, TypeScript, and Tailwind CSS frontend for **InsightEngine**.

For overall system architecture and collaborator guidelines, see the [Root README](../README.md) and [Contributing Guide](../CONTRIBUTING.md).

---

## Tech Stack

- **Next.js:** `16.3.4` (App Router)
- **React:** `19.2.8`
- **TypeScript:** `5.x`
- **Styling & Icons:** Tailwind CSS v4 (`@tailwindcss/postcss`), `lucide-react`

---

## Application Routes (`app/`)

| Route | Purpose |
|---|---|
| `/` | Platform overview and entry landing page |
| `/login`, `/signup` | User authentication and registration |
| `/dashboard` | Executive overview, recent decisions, and knowledge base health summary |
| `/new-decision` | Strategic decision intake (`automotive_bev` or `walmart_us`, options, agent selection) |
| `/analyses`, `/analyses/[id]` | Decision workflow execution tracking, specialist findings, and citations |
| `/recommendations` | Multi-criteria strategic recommendations and `WITHHELD` / `AVAILABLE` score display |
| `/simulation` | Isolated what-if scenario creation, execution, and baseline comparison |
| `/reports`, `/reports/[id]` | 20-section Executive Decision Report viewer and PDF download |
| `/knowledge-base` | Unified Knowledge Base Explorer (Overview, Sources, Chunks, Structured Data, Semantic Search) |
| `/profile`, `/settings` | Account profile and workspace preferences |
| `/admin/*` | Admin views (`/admin`, `/admin/audit`, `/admin/ingestion`, `/admin/knowledge`, `/admin/system`, `/admin/users`) |

---

## Architecture & API Integration

- **Authentication Context ([`components/AuthContext.tsx`](components/AuthContext.tsx)) & Guards ([`components/ProtectedRoute.tsx`](components/ProtectedRoute.tsx)):** Manages authenticated user session state via `/api/auth/me` and protects authenticated/admin pages inside [`components/AppShell.tsx`](components/AppShell.tsx).
- **Typed API Client ([`lib/api.ts`](lib/api.ts) & [`lib/types.ts`](lib/types.ts)):** Sends requests with `credentials: "include"` so `HttpOnly` JWT cookies work seamlessly with FastAPI CORS (`http://localhost:3000` → `http://localhost:8000`).
- **Null-Safe Formatting:** Financial metrics and Qdrant point counts (`qdrant_points_count` / `qdrant_point_count`) guard `.toLocaleString()` calls and preserve `WITHHELD` / `NULL` states rather than substituting zero.

---

## Setup & Local Development

1. Install dependencies:
   ```powershell
   cd frontend
   npm ci
   ```
2. Configure environment variables (never commit `.env.local` or place secrets in `NEXT_PUBLIC_*` variables):
   ```powershell
   Copy-Item .env.example .env.local
   ```
   Ensure `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`.
3. Start the development server (with the FastAPI backend running on port `8000`):
   ```powershell
   npm run dev
   ```
   Open [http://localhost:3000](http://localhost:3000).

---

## Typechecking & Production Build

```powershell
cd frontend

# TypeScript verification
npx tsc --noEmit

# Production build (use --webpack on Windows to avoid Next.js 16 Turbopack PostCSS panic)
npx next build --webpack

# ESLint check
npm run lint
```

> **Next.js Agent Files Note:** `frontend/AGENTS.md` and `frontend/CLAUDE.md` contain Next.js 16's managed agent-rules block (`node_modules/next/dist/server/lib/generate-agent-files.js`). Retaining them keeps the working tree clean when running `next dev`.
