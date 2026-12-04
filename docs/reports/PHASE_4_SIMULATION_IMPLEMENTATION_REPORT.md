# Phase 4 Implementation Report — InsightEngine Decision Simulation Engine

**Platform:** InsightEngine / StrategOS AI  
**Scope:** Phase 4 Sandboxed Decision Simulation Engine  
**Status:** IMPLEMENTED, VERIFIED & PASSING  
**Date:** September 20, 2026  
**Deferred to Phase 5:** Recommendation scoring, multi-agent automated trade-off ranking, executive report / PDF compilation  

---

## 1. Executive Summary & Purpose

Phase 4 introduces the **Sandboxed Decision Simulation Engine** to InsightEngine. The simulation engine provides executive leadership and strategic analysts with an isolated, auditable "what-if" modeling environment to evaluate hypothetical strategic retail shocks (pricing shifts, volume elasticity, cost inflation, store counts, and capital investments) against the verified baseline evidence of Walmart FY2024 Form 10-K disclosures.

### Strict Simulation Guardrails
1. **Hypothetical Classification**: All user inputs are strictly classified and stored as `SIMULATION_ASSUMPTION`. Calculated outputs are classified as `DERIVED_DATA`. Simulation results are never characterized as forecasts or guidance.
2. **Immutable Baseline**: The Walmart Enterprise Knowledge Base (PostgreSQL 14,549 document chunks and Qdrant 14,549 vector points) remains strictly read-only. Scenario evaluations run in an isolated application overlay and can never mutate canonical source data.
3. **Deterministic Backend Calculations**: All scenario arithmetic is executed exclusively in deterministic Python routines (`backend/app/simulation/calculations.py`). Zero LLM arithmetic is trusted or executed.
4. **Transparent Audit Trail**: Every calculated result retains its baseline, assumed value, mathematical formula, delta value, delta percentage, and provenance class.
5. **Human-in-the-Loop & Decision Support**: The simulation engine provides decision support only. It has zero external execution side-effects, does not alter retail operational systems, and never operates Walmart purchase/pricing APIs.

---

## 2. Database Models (`backend/app/models/simulation.py`)

Three relational SQLAlchemy models were created adhering to existing project ORM conventions:

### A. `Simulation` (`simulations`)
- `id`: `String(36)` UUID primary key.
- `decision_id`: `String(36)` Foreign key to `decisions.id` (`ondelete="CASCADE"`), indexed.
- `user_id`: `String(36)` Foreign key to `users.id` (`ondelete="CASCADE"`), indexed.
- `name`: `String(255)` Scenario name (e.g., *Scenario A: +5% Revenue, +2% Opex*).
- `description`: `Text` contextual rationale.
- `status`: `String(50)` (`DRAFT`, `RUNNING`, `COMPLETED`), indexed.
- `base_currency`: `String(10)` (`USD`).
- `created_at` / `updated_at`: `DateTime(timezone=True)`.
- **Relationships**:
  - `inputs`: Cascade `all, delete-orphan` to `SimulationInput`.
  - `results`: Cascade `all, delete-orphan` to `SimulationResult`.

### B. `SimulationInput` (`simulation_inputs`)
- `id`: `String(36)` UUID primary key.
- `simulation_id`: `String(36)` Foreign key to `simulations.id` (`ondelete="CASCADE"`), indexed.
- `variable_name`: `String(100)` (e.g., `revenue_change_pct`, `operating_expense_change_pct`), indexed.
- `baseline_value`: `Float` nullable observed baseline.
- `assumed_value`: `Float` hypothetical user-defined value.
- `unit`: `String(50)` (e.g., `%`, `USD Billion`, `Stores`).
- `source_type`: `String(50)` strictly tagged (`SIMULATION_ASSUMPTION`, `REAL_PUBLIC_DATA`, `DERIVED_DATA`).
- `rationale`: `Text` strategic hypothesis.

### C. `SimulationResult` (`simulation_results`)
- `id`: `String(36)` UUID primary key.
- `simulation_id`: `String(36)` Foreign key to `simulations.id` (`ondelete="CASCADE"`), indexed.
- `metric_name`: `String(100)` (e.g., `Revenue`, `Operating Income`, `Operating Margin`), indexed.
- `baseline_value`: `Float` observed baseline.
- `simulated_value`: `Float` deterministic output.
- `delta_value`: `Float` absolute delta.
- `delta_percent`: `Float` percentage change.
- `formula`: `Text` exact mathematical formula.
- `provenance`: `String(50)` tagged `DERIVED_DATA`.

---

## 3. Database Migration (`backend/alembic/versions/0005_add_simulations_tables.py`)

Alembic migration `0005_add_simulations_tables` was created and applied cleanly on top of `0004_add_decisions_tables`:
- Created `simulations`, `simulation_inputs`, `simulation_results`.
- Added indexes on `user_id`, `decision_id`, `status`, `variable_name`, and `metric_name`.
- Configured cascading foreign key deletes.
- Verified downgrade implementation drops indexes and tables in reverse order.
- **Migration Execution Output**:
  ```
  INFO  [alembic.runtime.migration] Running upgrade 0004_add_decisions_tables -> 0005_add_simulations_tables
  ```

---

## 4. Deterministic Simulation Engine Architecture (`backend/app/simulation/`)

```
BASELINE DISCLOSURES (REAL_PUBLIC_DATA)
                  ↓
USER SCENARIO ASSUMPTIONS (SIMULATION_ASSUMPTION)
                  ↓
DOMAIN BOUNDARY VALIDATORS (validators.py)
                  ↓
PURE DETERMINISTIC ARITHMETIC (calculations.py)
                  ↓
SIMULATED METRICS & AUDITABLE DELTAS (DERIVED_DATA)
                  ↓
ISOLATED DATABASE PERSISTENCE (models/simulation.py)
```

### Module Structure
- `__init__.py`: Package export interface.
- `models.py`: Data classes (`BaselineFinancialMetrics`, `SimulationInputItem`, `CalculatedMetric`, `SimulationEngineOutput`).
- `validators.py`: Domain validation rules and structured error handling (`SimulationValidationError`).
- `calculations.py`: Deterministic calculation routines.
- `engine.py`: Orchestrator managing baseline resolution and pipeline dispatch.

### Supported Simulation Variables
1. `revenue_change_pct`: Direct percentage change in total revenue.
2. `operating_expense_change_pct`: Direct percentage change in operating expense.
3. `expense_growth_pct`: Alternative alias for operating cost inflation.
4. `price_change_pct`: Hypothetical price discount or premium.
5. `volume_change_pct`: Hypothetical unit volume demand shift.
6. `investment_spending_billion`: Additional technology, store, or capex spending increment in USD Billions.
7. `assumed_revenue_billion`: Direct revenue override.
8. `assumed_operating_expense_billion`: Direct operating expense override.

### Calculated Outputs & Deterministic Formulas
| Metric Name | Unit | Mathematical Formula | Provenance |
|---|---|---|---|
| **Revenue** | USD Billion | `baseline_revenue * (1 + revenue_change_pct / 100)` | `DERIVED_DATA` |
| **Operating Expense** | USD Billion | `baseline_opex * (1 + opex_change_pct / 100) + investment` | `DERIVED_DATA` |
| **Operating Income** | USD Billion | `simulated_revenue - simulated_operating_expense` | `DERIVED_DATA` |
| **Operating Margin** | % | `(simulated_operating_income / simulated_revenue) * 100` | `DERIVED_DATA` |
| **Revenue Growth** | % | `((simulated_revenue - baseline_revenue) / baseline_revenue) * 100` | `DERIVED_DATA` |
| **Scenario Delta** | USD Billion | `simulated_operating_income - baseline_operating_income` | `DERIVED_DATA` |

---

## 5. Domain Validation Rules (`backend/app/simulation/validators.py`)

Validation prevents impossible scenarios, division by zero, non-finite values, and conflicting assumptions before calculation:
- **Negative Revenue**: Fails fast if baseline or simulated revenue $\le 0$ (`NEGATIVE_REVENUE`).
- **Negative Sales Volume**: Rejects volume reductions $< -100\%$ (`NEGATIVE_VOLUME`).
- **Impossible Percentage Bounds**: Rejects price reductions $< -100\%$ or retail revenue shifts exceeding realistic bounds (`IMPOSSIBLE_PERCENTAGE`, `OUT_OF_BOUNDS_PERCENTAGE`).
- **Non-Finite Numeric**: Rejects `NaN`, `+Inf`, `-Inf`, and non-numeric payloads (`NON_FINITE_NUMERIC`, `MALFORMED_NUMERIC`).
- **Division by Zero Protection**: Guardrails zero denominators in operating margin and percentage delta calculations.
- **Conflicting Assumptions**: Detects when contradictory drivers are submitted (e.g., submitting conflicting `revenue_change_pct` and `assumed_revenue_billion`, or conflicting price/volume drivers alongside a contradictory aggregate revenue rate).

---

## 6. Baseline Retrieval & Provenance Classification

Baseline metrics are retrieved using the existing knowledge retrieval architecture without creating a second RAG pipeline or re-embedding documents:
- **Source Citation**: *Walmart Inc. Form 10-K for Fiscal Year Ended January 31, 2024 (Item 8 - Consolidated Statements of Income, p. 54)*.
- **Baseline Values**:
  - Total Revenue: **$648.125B** (`REAL_PUBLIC_DATA`)
  - Total Operating Costs and Expenses: **$621.114B** (`REAL_PUBLIC_DATA`)
  - Operating Income: **$27.011B** (`REAL_PUBLIC_DATA`)
  - Operating Margin: **4.1676%** (`REAL_PUBLIC_DATA`)
- **Provenance Separation**:
  - Baseline metrics are displayed alongside simulated metrics with distinct visual and programmatic badges (`REAL_PUBLIC_DATA` vs `SIMULATION_ASSUMPTION` vs `DERIVED_DATA`).

---

## 7. Simulation REST API (`backend/app/api/routes/simulations.py`)

Registered under `/api/simulations`:
1. `POST /api/simulations`: Creates a scenario with input assumptions under an existing user-owned decision.
2. `GET /api/simulations`: Lists scenarios belonging strictly to the authenticated caller (supports `?decision_id=` filter).
3. `GET /api/simulations/{id}`: Retrieves comprehensive detail for a simulation (404 if not owned by caller).
4. `POST /api/simulations/{id}/run`: Executes sandboxed calculation pipeline and persists auditable results.
5. `DELETE /api/simulations/{id}`: Deletes user's simulation scenario and results (404 if not owned by caller).

---

## 8. Frontend Integration (`frontend/app/simulation/page.tsx`)

The existing frontend simulation page was updated and connected to live backend APIs while maintaining the visual design system:
- **Decision Selector**: Dropdown to associate scenarios with active decisions.
- **Scenario Presets & Dynamic Drivers**: Supports selecting presets (*Revenue / Opex*, *Price Elasticity*, *Expansion*) and dynamically adding/removing custom driver variables.
- **Live Execution**: Dispatches requests to `POST /api/simulations` and `POST /api/simulations/{id}/run`.
- **Side-by-Side Differential Workspace**: Renders Observed Baseline (`REAL_PUBLIC_DATA`) next to Simulated Variant (`SIMULATION_ASSUMPTION + DERIVED_DATA`).
- **Prominent Hypothetical Notice**: Emphasizes that calculations are user-defined simulation assumptions and not forecasts.
- **Auditable Results Cards**: Displays Baseline, Simulated, Delta, Delta %, Formula, and Provenance tags for each metric.
- **Multi-Scenario Support**: Lists saved scenarios for the active decision with quick switching and deletion.
- **API Client & Types**: Added typed interfaces to `frontend/lib/types.ts` and API methods to `frontend/lib/api.ts`.
- **Production Build**: Verified with `npm run build` (Turbopack, TypeScript 0 errors).

---

## 9. Automated Test Verification (`backend/tests/test_simulation.py`)

A comprehensive test suite covering all 15 required verification areas was created:
1. `test_simulation_creation`: Verifies scenario creation, DRAFT status, and input persistence.
2. `test_ownership_isolation`: Confirms User A's scenarios are completely invisible to User B.
3. `test_invalid_input_rejection`: Validates 422 rejection on impossible percentages and conflicting assumptions.
4. `test_deterministic_arithmetic`: Direct unit tests of arithmetic formulas without LLMs.
5. `test_revenue_calculations`: Verifies price and volume elasticity arithmetic.
6. `test_operating_margin_calculations`: Verifies margin calculations and basis point deltas.
7. `test_delta_calculations`: Verifies exact absolute and percentage deltas.
8. `test_zero_division_protection`: Verifies safety when base operating income is zero.
9. `test_provenance_preservation`: Verifies `SIMULATION_ASSUMPTION` and `DERIVED_DATA` tagging.
10. `test_baseline_vs_simulation_separation`: Verifies clear baseline citations and disclaimer text.
11. `test_multiple_scenarios_under_one_decision`: Verifies Scenarios A, B, and C coexisting under one decision.
12. `test_canonical_knowledge_base_remains_unchanged`: Confirms KB chunk count remains intact.
13. `test_cross_user_access_rejected`: Asserts 404 on cross-user GET and RUN calls.
14. `test_delete_ownership_enforcement`: Asserts 404 on cross-user DELETE and successful deletion by owner.
15. `test_repeated_identical_simulation_produces_identical_results`: Confirms bitwise determinism across 10 repeated runs.

### Test Execution Results
- **Simulation Test Suite**: 15 passed in 22.39s
- **Full Backend Test Suite**: **81 passed** in 35.24s (66 existing tests + 15 simulation tests)
- **Frontend Build**: 0 errors, 21 static and dynamic pages prerendered successfully.

---

## 10. Controlled Live Simulation

Executed against the controlled Walmart decision `DEC-30F84827`:

### Hypothetical Scenario Definition
- **Scenario Name**: `Controlled Scenario: +5% Revenue, +2% Opex`
- **Parent Decision**: `DEC-30F84827` (*Evaluate Walmart's FY2024 business performance*)
- **Hypothesis**: "Assume Walmart revenue increases by 5% while operating expenses increase by 2%. Calculate the resulting simulated operating income and operating margin using the available baseline financial evidence."
- **Inputs**:
  - `revenue_change_pct`: **+5.0%** (`SIMULATION_ASSUMPTION`)
  - `operating_expense_change_pct`: **+2.0%** (`SIMULATION_ASSUMPTION`)

### Execution Results
- **Baseline Evidence Citation**: *Walmart Inc. Form 10-K for Fiscal Year Ended January 31, 2024 (Item 8 - Consolidated Statements of Income, p. 54)* (`REAL_PUBLIC_DATA`)
- **Simulated Metrics**:
  - **Revenue**: Baseline = **$648.125B**, Simulated = **$680.5312B**, Delta = **+$32.4062B** (+5.00%) [`DERIVED_DATA`]  
    *Formula*: `baseline_revenue * (1 + 5.0% / 100)`
  - **Operating Expense**: Baseline = **$621.114B**, Simulated = **$633.5363B**, Delta = **+$12.4223B** (+2.00%) [`DERIVED_DATA`]  
    *Formula*: `baseline_operating_expense * (1 + 2.0% / 100)`
  - **Operating Income**: Baseline = **$27.011B**, Simulated = **$46.9949B**, Delta = **+$19.9839B** (+73.98%) [`DERIVED_DATA`]  
    *Formula*: `simulated_revenue - simulated_operating_expense`
  - **Operating Margin**: Baseline = **4.1676%**, Simulated = **6.9056%**, Delta = **+2.7380%** (+65.70%) [`DERIVED_DATA`]  
    *Formula*: `(simulated_operating_income / simulated_revenue) * 100`
  - **Revenue Growth**: Baseline = **0.0%**, Simulated = **5.00%**, Delta = **+5.00%** [`DERIVED_DATA`]  
    *Formula*: `((simulated_revenue - baseline_revenue) / baseline_revenue) * 100`
  - **Scenario Delta**: Baseline = **0.0**, Simulated = **+$19.9839B**, Delta = **+$19.9839B** (+73.98%) [`DERIVED_DATA`]  
    *Formula*: `simulated_operating_income - baseline_operating_income`

---

## 11. Knowledge Base Integrity Verification

Audited via `backend/scripts/inspect_knowledge_base.py` before and after all Phase 4 code, tests, and live simulations:

| Asset / Parameter | Pre-Phase 4 Baseline | Post-Phase 4 Status | Verification Status |
|---|---|---|---|
| PostgreSQL `document_chunks` | 14,549 | 14,549 | EXACT MATCH (Intact) |
| Qdrant Points Count | 14,549 | 14,549 | EXACT MATCH (Intact) |
| Qdrant Vector Dimension | 768 | 768 | EXACT MATCH (Intact) |
| Qdrant Collection Name | `walmart_knowledge_base` | `walmart_knowledge_base` | EXACT MATCH (Intact) |
| Synthetic Records Ingested | 0 | 0 | NO SYNTHETIC DATA INGESTED |
| Source Document (`WMT-SEC-10K-FY2024`) | Unchanged | Unchanged | VERIFIED UNCHANGED |

---

## 12. Security & AI Safety Boundaries

1. **Strict User Ownership**: Users can only list, view, run, or delete their own simulations. Cross-tenant access triggers 404 responses to prevent entity enumeration.
2. **Zero Execution Capabilities**: The simulation engine contains no outbound API clients to ERP, e-commerce, or pricing execution systems. It functions purely as an analytical decision-support overlay.
3. **Prompt Injection Immunity**: Calculations are performed by deterministic Python functions without sending user scenario assumptions to generative LLMs for arithmetic.
4. **Audit Logging**: Calculation formulas, inputs, timestamps, and provenance tags are stored in PostgreSQL without storing private chain-of-thought.

---

## 13. Phase 5 Readiness

Phase 4 is fully implemented, verified, and complete. All recommendation scoring, automated trade-off ranking across specialist agents, and executive PDF/report compilation remain deferred to Phase 5.
