# InsightEngine — Automotive Domain Temporal and Provenance Policy

**Policy Identifier:** `POL-AUTO-TEMPORAL-PROVENANCE-V1`  
**Effective Date:** 2026-10-11  
**Project:** InsightEngine (*InsightEngine: An Enterprise Decision Intelligence Platform using Agentic AI and RAG*)  
**Domain:** Automotive BEV (Ford Focus Domain / Phase 1 Step 2 Onward)  
**Status:** **APPROVED AND FROZEN (Option B Architecture)**  

---

## 1. Executive Context & Decision Alignment

During Phase 1 Step 1.1 audit verification, raw NHTSA primary source responses for Model Year 2023 vehicles were determined to contain cumulative events acquired through October 2026 rather than being confined to Calendar Year 2023.

Executive decision **Option B** has been formally approved:
> **Retain the complete authentic MY2023 vehicle complaint and recall snapshots, with a separately identifiable CY2023 historical subset and explicitly retrospective later evidence.**

This document establishes the binding implementation rules that govern data preservation, relational schema modeling, vector indexing, deterministic financial calculations, agent reasoning, and simulation execution across all subsequent phases.

---

## 2. Core Policy Principles & Rules

### Rule 1: Preservation of Raw Source Artifacts
* All original NHTSA JSON response files in `data/raw/automotive/` (`nhtsa_complaints_*.json`, `nhtsa_recalls_*.json`, `nhtsa_safety_*.json`) must remain preserved **byte-for-byte and hash-for-hash**.
* No ingestion pipeline, ETL script, or test runner may overwrite, filter, truncate, or re-download these files.

### Rule 2: Source Date Semantic Fidelity
* The complaint filing date (`dateComplaintFiled`, `MM/DD/YYYY`) and the recall submission report date (`ReportReceivedDate`, `DD/MM/YYYY`) must be stored as dedicated, typed temporal fields in the relational schema.
* **Incident dates (`dateOfIncident`) must never be treated as filing dates** or used as temporal cutoff filters. Consumer-reported incident dates contain subjective recollections and missing/placeholder values (e.g., `12/31/1969`).

### Rule 3: Dual-Horizon Temporal Segmentation
All automotive quality and defect records must support two distinct analytical perspectives:
1. **CY2023 Historical Baseline:** A strict historical view restricted to complaints officially filed on or before `2023-12-31` and recall campaigns officially recorded on or before `2023-12-31`.
2. **Retrospective Lifecycle Evidence:** Events occurring after `2023-12-31` (up through October 2026) represent multi-year field reliability, component maturation, and long-term durability evidence.
* **Separation of Temporal Scope:** Every ingested complaint and recall record must carry an explicit temporal scope tag (e.g., `temporal_bracket: 'CY2023_HISTORICAL' | 'RETROSPECTIVE_LIFECYCLE'` and boolean flag `is_cy2023_event: bool`).
* **Availability Constraint:** Ingestion pipelines, agent prompts, and report generators must **never claim or imply that post-2023 evidence was known or available to decision-makers during CY2023**.

### Rule 4: Exposure Denominator Requirement for Failure Rates
* Raw complaint counts must **never** be cited or compared across vehicles as failure rates or quality indices without compatible, verified exposure denominators.
* Any comparative defect frequency metric must be normalized against verified vehicle exposure (e.g., complaints per 10,000 vehicles sold or delivered in the corresponding market period).
* Denominators and numerators must align temporally: CY2023 sales volumes (e.g., Ford Q4/FY2023 sales release and SEC Form 8-K Exhibit 99) may only be paired with CY2023-filed complaints. Retrospective lifetime complaint comparisons require lifetime cumulative delivery estimates clearly labeled as derived approximations.

### Rule 5: Non-Negotiable Data Provenance Classification
In accordance with `AGENTS.md` and `data/provenance_schema.json`:
* **`REAL_PUBLIC_DATA`:** Direct primary source records ingested from SEC filings (Form 10-K, Form 8-K Ex-99), NHTSA API responses, and EPA vehicle certification databases.
* **`DERIVED_DATA`:** All calculated metrics (e.g., complaints per 10k deliveries, year-over-year sales growth, financial margins, normalized defect rates). All derived metrics must document formula version, input source IDs, calculation timestamp, and lineage.
* **`SIMULATION_ASSUMPTION`:** Hypothetical scenario inputs, price elasticity parameters, market share shifts, or counterfactual projections generated within sandboxed simulation runs. Must never mutate source records or be represented as observed facts.
* **Separation of Classification and Temporal Scope:** Provenance class (`REAL_PUBLIC_DATA`, `DERIVED_DATA`, etc.) defines factual origin and authority; temporal scope (`CY2023` vs `POST_2023`) defines historical contemporaneousness. Both attributes must be stored independently and never conflated.

---

## 3. Summary Mapping Table for Database Ingestion (Phase 1 Step 2)

| Data Entity | Primary Source File | Stored Date Field | CY2023 Cutoff Rule | Post-2023 Handling | Provenance Class |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Consumer Complaints** | `nhtsa_complaints_*_my2023.json` | `filing_date` (from `dateComplaintFiled`) | `filing_date <= '2023-12-31'` | Ingested with `is_cy2023_event = False` | `REAL_PUBLIC_DATA` |
| **Safety Recalls** | `nhtsa_recalls_*_my2023.json` | `recall_report_date` (from `ReportReceivedDate`) | `recall_report_date <= '2023-12-31'` | Ingested with `is_cy2023_event = False` | `REAL_PUBLIC_DATA` |
| **Vehicle Specifications** | `epa_fueleconomy_my2023_data.zip` | Regulatory certification year | Model Year 2023 specifications | Baseline vehicle specification | `REAL_PUBLIC_DATA` |
| **Ford Sales Volumes** | `sec_ford_2023_q4_sales_8k_ex99.htm` & `q4_2023_sales_final.pdf` | Filing date: 2024-01-04 | CY2023 / Q4 2023 delivered units | Authoritative CY2023 volume baseline | `REAL_PUBLIC_DATA` |
| **Competitor Financials** | `sec_*_2023_10k.htm` | Filing dates: FY2023 (ended 12/31/2023) | FY2023 audited financials | Authoritative FY2023 financial baseline | `REAL_PUBLIC_DATA` |
| **Normalized Defect Rates** | Computed by backend python service | Calculation execution timestamp | Uses CY2023 complaints / CY2023 sales | Uses lifetime complaints / lifetime sales | `DERIVED_DATA` |
