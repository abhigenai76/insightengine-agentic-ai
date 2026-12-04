# INSIGHTENGINE -- AIRLINE DOMAIN MIGRATION IMPLEMENTATION PLAN
**Document Version:** 1.3.2 (Final Phase 0 Architecture & Implementation Blueprint)  
**Phase:** Phase 1 -- Source Acquisition & Verification (In Progress)  
**Execution Mode:** PHASE 1 ACTIVE EXECUTION (Authorized by User)  
**Target Repository:** `C:\InsightEngine`  
**Target Industry:** U.S. Airline Industry  
**Focal Company:** Delta Air Lines, Inc. (NYSE: DAL, CIK: 0000027904)  
**Primary Competitors:** United Airlines Holdings, Inc. (NASDAQ: UAL, CIK: 0000100517), American Airlines Group Inc. (NASDAQ: AAL, CIK: 0000006201)  
**Target Decision Question:** *"Should Delta Air Lines prioritize capacity expansion or operational reliability and customer experience improvements to strengthen its competitive position?"*  
**FROZEN CASE STUDY PERIOD:** `FY2023 / CY2023`  
*(Enforces temporal alignment across Delta, United, American, BTS, and DOT datasets. Any source published in 2024 is strictly valid provided it reports official CY2023 performance data.)*  
**Date:** October 4, 2026  

---

## TABLE OF CONTENTS
1. [Objective & Architectural Alignment](#1-objective--architectural-alignment)
2. [Non-Negotiable Data Policy & Provenance Framework](#2-non-negotiable-data-policy--provenance-framework)
3. [Official Primary Source Strategy & Verification Catalog](#3-official-primary-source-strategy--verification-catalog)
4. [Dual-Path Retrieval Architecture (Semantic + Structured)](#4-dual-path-retrieval-architecture-semantic--structured)
5. [Domain Coverage & Multi-Source Agent Matrix](#5-domain-coverage--multi-source-agent-matrix)
6. [Dataset Size Strategy & Storage Tiering](#6-dataset-size-strategy--storage-tiering)
7. [Unified Knowledge Base Architecture & Qdrant Strategy](#7-unified-knowledge-base-architecture--qdrant-strategy)
8. [Walmart Legacy Data Handling & Isolation](#8-walmart-legacy-data-handling--isolation)
9. [Airline Database Design & Financial Provenance Architecture](#9-airline-database-design--financial-provenance-architecture)
10. [Customer Behavior Intelligence Design (DOT ATCR & Submissions)](#10-customer-behavior-intelligence-design-dot-atcr--submissions)
11. [Market Intelligence Design](#11-market-intelligence-design)
12. [Competitor Intelligence Design (Multi-Source Matrix)](#12-competitor-intelligence-design-multi-source-matrix)
13. [Financial Analysis & Arithmetic Separation Design](#13-financial-analysis--arithmetic-separation-design)
14. [Deterministic Simulation Engine Design & Decoupled Revenue Model](#14-deterministic-simulation-engine-design--decoupled-revenue-model)
15. [Strategic Recommendation Engine & Option Guardrails](#15-strategic-recommendation-engine--option-guardrails)
16. [Demonstration Decision Specification & Status Guardrails](#16-demonstration-decision-specification--status-guardrails)
17. [Canonical Knowledge Base CSV Export Specification](#17-canonical-knowledge-base-csv-export-specification)
18. [CSV Export API Endpoint & Admin-Only RBAC Design](#18-csv-export-api-endpoint--admin-only-rbac-design)
19. [CSV Reproducibility & Cryptographic Integrity](#19-csv-reproducibility--cryptographic-integrity)
20. [Verifiable Source Manifest Specification](#20-verifiable-source-manifest-specification)
21. [Authenticity & Verification Protocols](#21-authenticity--verification-protocols)
22. [Gemini Embedding Cost & Volume Control](#22-gemini-embedding-cost--volume-control)
23. [Specialist Agent Prompt & Grounding Refactoring](#23-specialist-agent-prompt--grounding-refactoring)
24. [Demonstration State Management & Active Demo Transition](#24-demonstration-state-management--active-demo-transition)
25. [Automated Test Suite Expansion Plan](#25-automated-test-suite-expansion-plan)
26. [Non-Regression & Enterprise Security Safeguards](#26-non-regression--enterprise-security-safeguards)
27. [Final Validation & Verification Checklist](#27-final-validation--verification-checklist)
28. [Post-Implementation Report Specification](#28-post-implementation-report-specification)
29. [Important Execution Rule & Approval Gate](#29-important-execution-rule--approval-gate)

---

## 1. OBJECTIVE & ARCHITECTURAL ALIGNMENT

InsightEngine is an enterprise decision intelligence platform built upon an auditable, multi-agent RAG architecture:
```
Authentication & RBAC
   └── Decision Management
         └── LangGraph Multi-Agent Orchestration
               └── Dual-Path Retrieval (Semantic RAG in Qdrant + Structured Metrics in PostgreSQL)
                     └── Specialist Agents (CEO, Finance, Market, Customer, Competitor)
                           └── Deterministic Simulation Engine (Python)
                                 └── Multi-Criteria Recommendation Synthesis
                                       └── Executive Decision Report & PDF Export (20 Sections)
```

The objective of this migration is to transition the **ACTIVE DEMONSTRATION DATASET** and domain configuration from Walmart / Retail to the **U.S. Airline Industry**, focusing on **Delta Air Lines (DAL)** and its primary network legacy carrier competitors, **United Airlines (UAL)** and **American Airlines (AAL)**.

### Target Business Decision
> *"Should Delta Air Lines prioritize capacity expansion or operational reliability and customer experience improvements to strengthen its competitive position?"*

### Frozen Case Study Period
To guarantee strict comparability and eliminate temporal distortion across peer carriers and agencies, the entire case study is anchored to:
$$\text{\textbf{FROZEN CASE STUDY PERIOD}} = \text{\textbf{FY2023 / CY2023}}$$
*All financial, market, operational, customer service quality, and competitor comparisons across Delta, United, American, BTS, and DOT must correspond to this exact baseline period. Regulatory reports published during calendar year 2024 (such as SEC 10-K filings filed in early 2024 or DOT consumer releases published in mid-2024) are fully valid and appropriate provided they disclose official CY2023 full-year performance data.*

### Strict Implementation Rule: No Hardcoded Facts
> [!CRITICAL]
> **"All numeric values appearing in this plan are planning examples only. During implementation every factual value must be extracted from the verified source files or calculated deterministically from verified source values."**  
> No example number in this plan may be inserted directly into production tables. Every factual datum must originate from an authenticated primary source download.

### Architecture Preservation Commitments
1. **End-to-End Pipeline Integrity:** The platform pipeline (Authentication, Decision Management, LangGraph, Role-based RAG, Specialist Agents, Simulation, Recommendation, Executive Report, and PDF generation) remains fully intact.
2. **Unified Enterprise Knowledge Base:** All domain knowledge resides in a single, shared enterprise repository (relational PostgreSQL tables + a unified active Qdrant vector collection `enterprise_knowledge_base`). No per-agent siloed databases or fragmented truth stores will be created.
3. **Phase 0 Execution Rule:** This plan is strictly descriptive. No source files, database schemas, vector collections, or application code will be altered until explicit user authorization is provided.

---

## 2. NON-NEGOTIABLE DATA POLICY & PROVENANCE FRAMEWORK

All newly ingested domain evidence must be **REAL, PUBLIC, AUTHENTIC, TRACEABLE, and ORIGINAL SOURCE DATA**. The synthetic data row count in production tables must remain strictly **ZERO**.

### Provenance Classification Taxonomy (5 Recognized Classifications)
Every datum, database row, vector chunk, dashboard metric, simulation input, and report claim must belong to one of five recognized classifications defined in `AGENTS.md`:

```
+-------------------------+
|     REAL_PUBLIC_DATA    | -- Published, traceable, public primary source data (SEC, BTS, DOT).
+------------+------------+
             | (Deterministic Python Transformations)
             v
+-------------------------+
|       DERIVED_DATA      | -- Auditable calculation (formula, inputs, version) derived from REAL_PUBLIC_DATA.
+-------------------------+

+-------------------------+
|  SIMULATION_ASSUMPTION  | -- User-defined hypothetical parameter strictly isolated to scenario runs.
+-------------------------+

+-------------------------+
|      SYNTHETIC_DATA     | -- Artificial/mock data strictly forbidden in production. Production count = 0.
+-------------------------+

+-------------------------+
|  INSUFFICIENT_EVIDENCE  | -- Explicit declaration when a domain lacks empirical public evidence.
+-------------------------+
```

### Absolute Data Integrity Rules
*   **Production Synthetic Record Count = ZERO:** Synthetic data generation for production records is strictly prohibited. `SYNTHETIC_DATA` exists in the taxonomy solely for test mocks and development isolation; production tables must verify exactly 0 synthetic rows.
*   **Mandatory Source Authenticity Verification Rule:**
    > *"Never claim a source is authentic merely because its filename or contents resemble an official source. The implementation must verify the source origin, official identifier/accession/dataset identifier, retrieval URL, reporting period, downloaded file hash, and provenance before ingestion."*
*   **Provenance Stamping:** Only `REAL_PUBLIC_DATA` may be ingested as factual source documents or operational metrics.
*   **Deterministic Calculations:** `DERIVED_DATA` can only be generated through reproducible, versioned Python calculations (e.g., margins, load factors, on-time rates, CASM-Ex). LLM arithmetic is strictly prohibited.
*   **Hypothetical Simulation Framing:** Any user-entered scenario variable must be stamped as `SIMULATION_ASSUMPTION` and accompanied by the mandatory disclaimer:
    > *"SIMULATION / HYPOTHETICAL / USER-DEFINED ASSUMPTION. These calculated figures represent synthetic scenario evaluations and must never be represented as actual operational results or guidance."*

---

## 3. OFFICIAL PRIMARY SOURCE STRATEGY & VERIFICATION CATALOG

The data acquisition strategy relies exclusively on **official U.S. government regulatory databases and statutory securities filings**. Third-party aggregators, Kaggle mirrors, unofficial GitHub repositories, and blog scrapings are strictly rejected.

### Official Primary Sources (Period: FY2023 / CY2023)

#### A. U.S. Securities and Exchange Commission (SEC EDGAR)
For the source manifest and ingestion pipeline, exact filing document URLs are designated as the primary retrieval endpoints (while browse URLs are preserved for human auditing):

*   **Delta Air Lines, Inc. (CIK: 0000027904):**
    *   *Filing:* Form 10-K Annual Report for the Fiscal Year ended December 31, 2023.
    *   *Official Identifier:* `0000027904-24-000003`
    *   *Canonical Source ID:* `SRC-SEC-DAL-2023-10K`
    *   *Official Primary URL:* `https://www.sec.gov/Archives/edgar/data/27904/000002790424000003/dal-20231231.htm`
    *   *Audit Browse URL:* `https://www.sec.gov/edgar/browse/?CIK=0000027904`
    *   *Scope:* Audited Consolidated Financial Statements, Item 1 (Business Strategy, Network, Fleet Renewal), Item 1A (Risk Factors), Item 7 (MD&A, CASM, PRASM, Fuel Price Sensitivity).
    *   *Target Agents:* Finance, CEO Planning, Competitor, Recommendation.
*   **United Airlines Holdings, Inc. (CIK: 0000100517):**
    *   *Filing:* Form 10-K Annual Report for the Fiscal Year ended December 31, 2023.
    *   *Official Identifier:* `0000100517-24-000027`
    *   *Canonical Source ID:* `SRC-SEC-UAL-2023-10K`
    *   *Official Primary URL:* `https://www.sec.gov/Archives/edgar/data/100517/000010051724000027/ual-20231231.htm`
    *   *Audit Browse URL:* `https://www.sec.gov/edgar/browse/?CIK=0000100517`
    *   *Scope:* Competitor Revenue, Operating Margin, ASM Growth Plans ("United Next"), Fleet Commitments.
    *   *Target Agents:* Competitor Intelligence, Finance.
*   **American Airlines Group Inc. (CIK: 0000006201):**
    *   *Filing:* Form 10-K Annual Report for the Fiscal Year ended December 31, 2023.
    *   *Official Identifier:* `0000006201-24-000010`
    *   *Canonical Source ID:* `SRC-SEC-AAL-2023-10K`
    *   *Official Primary URL:* `https://www.sec.gov/Archives/edgar/data/6201/000000620124000010/aal-20231231.htm`
    *   *Audit Browse URL:* `https://www.sec.gov/edgar/browse/?CIK=0000006201`
    *   *Scope:* Competitor Revenue, Operating Margin, Debt Amortization, Regional Feed Strategy, Unit Costs.
    *   *Target Agents:* Competitor Intelligence, Finance.

#### B. U.S. Bureau of Transportation Statistics (BTS)
*   **T-100 Domestic Market & Segment Data (CY2023):**
    *   *Dataset:* BTS TranStats T-100D Market & Segment Database.
    *   *Official Identifier:* `BTS-TRANSTATS-T100D-2023`
    *   *Canonical Source ID:* `SRC-BTS-T100-CY2023`
    *   *Official Primary URL:* `https://www.transtats.bts.gov/`
    *   *Scope:* Carrier system Available Seat Miles (ASM), Revenue Passenger Miles (RPM), Enplaned Passengers, Scheduled Departures, Aircraft Hours, and Average Stage Length.
    *   *Target Agents:* Market Intelligence, Finance Analysis, Competitor Intelligence.
*   **Airline Form 41 Financial Schedule P-1.2 & P-5.2 (CY2023):**
    *   *Dataset:* BTS Office of Airline Information Form 41 Carrier Financials.
    *   *Official Identifier:* `BTS-FORM41-SCHED-P12-P52-2023`
    *   *Canonical Source ID:* `SRC-BTS-FORM41-CY2023`
    *   *Official Primary URL:* `https://www.bts.gov/oai/financial-data`
    *   *Scope:* Operating expenses, aircraft fuel consumption and cost per gallon, maintenance costs, and total operating cost per available seat mile (CASM).
    *   *Target Agents:* Finance Analysis, Simulation Engine Baselines.

#### C. U.S. Department of Transportation (U.S. DOT)
The Customer and Operational intelligence domains utilize **two official DOT sources** for CY2023 to capture both operational service metrics and the revised consumer complaint taxonomy:

*   **Source 1: DOT Air Travel Consumer Report (ATCR) — Full-Year 2023 Operational Report:**
    *   *Issuing Agency:* Office of Aviation Consumer Protection (OACP).
    *   *Official Identifier:* `DOT-OST-OACP-ATCR-CY2023-ANNUAL`
    *   *Canonical Source ID:* `SRC-DOT-ATCR-CY2023-DEC`
    *   *Official Primary URL:* `https://www.transportation.gov/airconsumer/air-travel-consumer-reports`
    *   *Scope:* Flight Delays & On-Time Performance (A14 arrival rates, cancellation rates, tarmac delays), Mishandled Baggage Rates (reports per 1,000 checked items), and Oversales / Involuntary Denied Boardings (bumping rate per 10,000 passengers).
    *   *Target Agents:* Customer Behavior Agent, Operational Analysis, Competitor Intelligence.
*   **Source 2: Official DOT Release (July 5, 2024) — CY2023 Airline Consumer Submissions Data:**
    *   *Official Title:* *"Air Travel Consumer Report: June-December 2023, Full Year 2023 Airline Consumer Submissions Data"*
    *   *Issuing Agency:* U.S. Department of Transportation (Office of Aviation Consumer Protection).
    *   *Official Release Date:* July 5, 2024 (covering full-year CY2023 under the modernized submission classification system).
    *   *Official Identifier:* `DOT-ATCR-CY2023-SUBMISSIONS-20240705`
    *   *Canonical Source ID:* `SRC-DOT-ATCR-CY2023-SUB`
    *   *Official Primary URL:* `https://www.transportation.gov/briefing-room/air-travel-consumer-report-june-december-2023-full-year-2023-airline-consumer`
    *   *Scope:* Consumer grievance submissions and complaint-related evidence available under the revised DOT reporting methodology (categorized by flight problems, refunds, baggage, customer service, disability).
    *   *Target Agents:* Customer Behavior Agent.

---

## 4. DUAL-PATH RETRIEVAL ARCHITECTURE (SEMANTIC + STRUCTURED)

InsightEngine explicitly establishes **TWO coordinated retrieval paths** across the Knowledge Base. Raw tabular numeric records from BTS and DOT will **intentionally NOT be embedded into Qdrant** as vector points. Storing pure tabular numbers in a vector store degrades semantic retrieval quality and wastes embedding tokens. Instead, the architecture establishes separate semantic and structured retrieval methods that complement each other:

```
                                  SPECIALIST AGENT
                                         │
        ┌────────────────────────────────┴────────────────────────────────┐
        ▼ (Path A: Semantic Retrieval)                                    ▼ (Path B: Structured Metric Retrieval)
┌──────────────────────────────────────┐                ┌──────────────────────────────────────┐
│  KnowledgeBaseRetrievalService       │                │  StructuredMetricRetrievalService    │
│  - retrieve_for_airline_finance()    │                │  - get_airline_financial_metrics()   │
│  - retrieve_for_airline_market()     │                │  - get_airline_market_metrics()      │
│  - retrieve_for_airline_customer()   │                │  - get_airline_customer_metrics()    │
│  - retrieve_for_airline_competitor() │                │  - get_airline_operational_metrics() │
└──────────────────┬───────────────────┘                │  - get_airline_competitor_metrics()  │
                   │                                    └──────────────────┬───────────────────┘
                   ▼                                                       ▼
        ┌──────────────────────┐                                ┌──────────────────────┐
        │     QDRANT DB        │                                │    POSTGRESQL DB     │
        │ enterprise_knowledge_│                                │  airline_* tables    │
        │         base         │                                │ (metrics & records)  │
        └──────────────────────┘                                └──────────────────────┘
                   │                                                       │
                   ▼                                                       ▼
        Qualitative Context & MD&A                               Exact Numeric Facts & Ratios
```

### Retrieval Path Specifications
1. **Path A: Semantic Evidence Retrieval (Qdrant `enterprise_knowledge_base`):**
   * *Target Content:* Narrative disclosures, management discussion & analysis (MD&A), business strategies, strategic risks (Item 1A), DOT report methodology, and customer service qualitative policies.
   * *Methods:* `retrieve_for_airline_finance()`, `retrieve_for_airline_market()`, `retrieve_for_airline_customer()`, `retrieve_for_airline_competitor()`.
2. **Path B: Structured Metric Retrieval (PostgreSQL `airline_*` tables):**
   * *Target Content:* Audited numeric facts: Available Seat Miles (ASM), Revenue Passenger Miles (RPM), load factor %, enplanements, on-time arrival % (A14), cancellation rates, baggage mishandling rates, complaint counts by category, revenue, fuel expense, and CASM.
   * *Methods:*
     * `get_airline_market_metrics(airline_id, period)`: Returns traffic, capacity, and load factors.
     * `get_airline_customer_metrics(airline_id, period)`: Returns complaint counts and rates per 100k enplanements.
     * `get_airline_operational_metrics(airline_id, period)`: Returns on-time arrival %, cancellation %, and baggage rates.
     * `get_airline_financial_metrics(airline_id, period)`: Returns reported financials, fuel expense, and CASM.
     * `get_airline_competitor_metrics(airline_ids, period)`: Returns comparative matrix across Delta, United, and American.

Agents combine narrative evidence from Path A with verified numeric baselines from Path B to synthesize rigorous, audit-grounded intelligence.

## 5. DOMAIN COVERAGE & MULTI-SOURCE AGENT MATRIX

The multi-source matrix provides verified public source evidence for every specialist intelligence domain.

### Multi-Source Coverage Matrix

| Specialist Domain | Target Outcome After Acquisition | Primary Evidence Sources | Required Information Scope (Path A Narrative + Path B Structured) | Fallback Handling |
|---|---|---|---|---|
| **CEO Planning** | `COMPLETED` | Decision Context + Cross-Domain Findings | Strategic decomposition of capacity vs reliability; workstream assignments; operational constraints | Standard decomposition logic grounded in decision text |
| **Finance Analysis** | `COMPLETED` | `SRC-SEC-DAL-2023-10K`, `SRC-BTS-FORM41-CY2023` | **Path A:** MD&A disclosures, fuel hedging statements, capacity commentary.<br>**Path B:** Operating revenue, passenger revenue, fuel expense, reported ASM, salaries & benefits. | Declare `INSUFFICIENT_EVIDENCE` for missing operational line items |
| **Market Intelligence** | `COMPLETED` | `SRC-BTS-T100-CY2023`, `SRC-SEC-DAL-2023-10K` (MD&A) | **Path A:** Network expansion strategy, corporate travel recovery disclosures.<br>**Path B:** Available Seat Miles (capacity), RPM (demand), load factors, stage length. | Restrict findings strictly to SEC narrative disclosures |
| **Customer Behavior** | `COMPLETED` | `SRC-DOT-ATCR-CY2023-DEC`, `SRC-DOT-ATCR-CY2023-SUB` | **Path A:** DOT reporting standards, complaint classifications, airline response rules.<br>**Path B:** On-time arrival rate (A14), mishandled baggage rate per 1k, bumping rate per 10k, complaint counts by category. | Return `INSUFFICIENT_EVIDENCE` for missing operational periods |
| **Competitor Intelligence** | `COMPLETED` | `SRC-SEC-UAL-2023-10K`, `SRC-SEC-AAL-2023-10K`, `SRC-BTS-T100-CY2023`, `SRC-DOT-ATCR-CY2023-DEC` | **Path A:** Peer 10-K business strategy, fleet plans, competitive risks.<br>**Path B:** Peer operating margins, ASM growth rates, peer on-time performance (A14), peer baggage rates from DOT/BTS. | Limit analysis to Delta 10-K Item 1A competitor risk disclosures |
| **Simulation Engine** | `COMPLETED` | Real Delta FY2023 Financial Baselines | Baseline revenue, operating expenses, fuel cost, capacity; deterministic hypothetical parameter shifts. | Retain verified baseline with mandatory audit disclaimer |
| **Recommendation** | `COMPLETED` | Synthesized Multi-Agent Outputs + Simulations | Multi-criteria scoring across Options A, B, and C; evidence gap and conflict reconciliation. | Reconcile available evidence; lower evidence support score |

---

## 6. DATASET SIZE STRATEGY & STORAGE TIERING

To prevent ballooning vector storage and avoid unnecessary embedding costs, the system enforces a strict two-path data ingestion architecture:

```
                               RAW SOURCE FILES
                                      │
              ┌───────────────────────┴───────────────────────┐
              ▼                                               ▼
       STRUCTURED DATA                               NARRATIVE DOCUMENTS
 (BTS T-100, Form 41, DOT Tables)               (SEC 10-K Filings, ATCR Summaries)
              │                                               │
              ▼                                               ▼
     POSTGRESQL RELATIONAL                             QDRANT VECTOR DB
      (Tier A & Tier B)                           (Semantic Chunk Embeddings)
              │                                               │
    - Numeric facts & metrics                       - Executive letters & MD&A
    - Relational joins & time-series                - Risk factors & disclosures
    - Provenance & audit tables                     - Qualitative customer themes
```

### Storage Layer Allocation

| Data Asset | Storage Layer | Processing Method | Gemini Embedding Call? |
|---|---|---|---|
| **BTS T-100 Traffic Records** | **PostgreSQL** (`airline_market_metrics`) | Normalized into relational rows: carrier, period, ASM, RPM, departures, load factor. | **NO** (Zero embeddings; queried via `get_airline_market_metrics()`). |
| **BTS Form 41 Expense Tables** | **PostgreSQL** (`airline_financial_metrics`) | Normalized financial metrics: fuel expense, labor expense, total opex. | **NO** (Zero embeddings; queried via `get_airline_financial_metrics()`). |
| **DOT Consumer Tables** | **PostgreSQL** (`airline_customer_metrics`, `airline_operational_metrics`) | Structured operational records: on-time %, mishandled baggage rates, complaints by category. | **NO** (Zero embeddings; queried via `get_airline_customer_metrics()`). |
| **SEC Form 10-K Narrative** | **Qdrant** (`enterprise_knowledge_base`) + **PostgreSQL** (`document_chunks`) | Chunked into ~500-token semantic segments with 50-token overlap, retaining page numbers and headings. | **YES** (`gemini-embedding-2`, 768 dimensions). |
| **DOT ATCR Executive Summaries** | **Qdrant** (`enterprise_knowledge_base`) + **PostgreSQL** (`document_chunks`) | Introductory methodology and annual consumer performance summaries. | **YES** (`gemini-embedding-2`, 768 dimensions). |

---

## 7. UNIFIED KNOWLEDGE BASE ARCHITECTURE & QDRANT STRATEGY

InsightEngine enforces a single unified enterprise Knowledge Base architecture for the active domain.

### Qdrant Collection Strategy (Resolved Architecture)
Rather than maintaining ambiguous alternatives, the Qdrant storage architecture is resolved as follows:

1. **Active Airline Collection:**
   * A dedicated collection named **`enterprise_knowledge_base`** will be created if absent and configured as the **ACTIVE** collection for all airline domain embeddings (`Settings.qdrant_collection_name = "enterprise_knowledge_base"`).
   * It is initialized with 768-dimensional float vectors (Cosine distance) matching Google Gemini `gemini-embedding-2`.
2. **Preserved Legacy Walmart Collection:**
   * The existing **`walmart_knowledge_base`** collection in Qdrant is **strictly preserved as an archived, immutable legacy collection**.
   * **Do NOT delete Walmart vectors.**
   * **Do NOT re-embed Walmart documents** merely for this migration.
   * Both collections coexist peacefully in Qdrant without cross-contamination.

### Multi-Domain Metadata Contract
All vectors indexed into `enterprise_knowledge_base` and registered in PostgreSQL `document_chunks` carry standardized payload metadata:

```json
{
  "industry": "airline",
  "company": "delta",
  "domain": "finance",
  "provenance_class": "REAL_PUBLIC_DATA",
  "source_id": "SRC-SEC-DAL-2023-10K",
  "document_id": "DAL-10K-2023-DOC",
  "chunk_id": "DAL-10K-2023-DOC-C0042",
  "page_number": 48,
  "reporting_period": "FY2023"
}
```

### Role-Based Filter Isolation
Specialist agents query the shared collection using distinct, strict metadata filters:

*   **Finance Agent Filter:** `industry == "airline" AND company == "delta" AND domain in ["finance", "company"]`
*   **Market Agent Filter:** `industry == "airline" AND domain in ["market", "operations"]`
*   **Customer Agent Filter:** `industry == "airline" AND domain in ["customers", "service_quality"]`
*   **Competitor Agent Filter:** `industry == "airline" AND (company in ["united", "american"] OR domain == "competitors")`
*   **CEO Planning Agent Filter:** `industry == "airline" AND company == "delta" AND domain == "company"`

---

## 8. WALMART LEGACY DATA HANDLING & ISOLATION

The existing Walmart dataset represents validated, auditable baseline work. It **must not be deleted, mutated, or corrupted**.

### Isolation Architecture
1. **Relational Database Isolation:**
   * Existing Walmart records in `sources`, `source_documents`, `document_chunks`, `decisions`, `simulations`, `recommendations`, and `reports` remain in PostgreSQL.
   * A new database migration adds an `industry` column (VARCHAR(50), default `'retail'`, indexed) to `sources`, `source_documents`, and `document_chunks`.
   * Existing Walmart rows are stamped with `industry = 'retail'`. All new airline rows will be stamped with `industry = 'airline'`.
2. **Qdrant Vector Isolation:**
   * As established in Section 7, the active airline system points to `enterprise_knowledge_base`.
   * The historical collection `walmart_knowledge_base` remains preserved in Qdrant for legacy auditability.
3. **Active Demo Decision Switching:**
   * The active demonstration decision loaded by the frontend and CLI will be updated to point to the new airline decision ID (`DEC-DAL-2024-CAP-VS-REL`).
   * Walmart decisions remain in PostgreSQL with status `ARCHIVED` or associated with their historical decision IDs, ensuring they do not appear in active demo navigation.

---

## 9. AIRLINE DATABASE DESIGN & FINANCIAL PROVENANCE ARCHITECTURE

The existing schema contains retail-specific tables (`products`, `stores`, `sales`, `prices`, `calendar_events`, `reviews`). Rather than forcing airline concepts into retail columns, we will introduce dedicated, normalized airline domain tables via a new Alembic migration (`0008_add_airline_domain_tables.py`).

### Strict Provenance Separation Across All Airline Domains
> [!CRITICAL]
> **Separation of Reported Source Facts from Derived Calculations:**  
> 1. **Reported Source Facts (`REAL_PUBLIC_DATA`):** Directly extracted without modification from official SEC 10-K, BTS, or DOT releases and stored in relational domain tables (`airline_financial_metrics`, `airline_market_metrics`, `airline_operational_metrics`, `airline_customer_metrics`). Every row holding raw reported values carries `provenance_class = "REAL_PUBLIC_DATA"`. Examples: reported operating revenue, passenger revenue, fuel expense, reported Available Seat Miles (capacity), Revenue Passenger Miles (traffic), departures, scheduled/cancelled flights, total consumer complaints, and complaint category counts.
> 2. **Derived Calculations & Ratios (`DERIVED_DATA`):** Any metric calculated or transformed from other stored values—including financial ratios (PRASM, CASM, CASM-Ex, Operating Margin, Fuel Share), operational rates, traffic ratios (Load Factor = `(revenue_passenger_miles / available_seat_miles) * 100`), and grievance rates (Complaint Rate per 100k enplanements)—must **NEVER** be labeled as `REAL_PUBLIC_DATA`. All derived calculations are computed deterministically via Python backend logic and persisted in `provenance_records` with `provenance_class = "DERIVED_DATA"`, formula lineage, input record IDs, and source citations.
> 3. **Rule:** Under no circumstances may any calculated or derived metric across any airline domain be tagged or stored as `REAL_PUBLIC_DATA`.

### Table Definitions

#### 1. `airlines`
Master profile of tracked commercial air carriers.
*   `airline_id` (PK, VARCHAR(10)): IATA / DOT carrier identifier (`DAL`, `UAL`, `AAL`).
*   `source_id` (FK to `sources.source_id`, VARCHAR(100), NOT NULL).
*   `airline_name` (VARCHAR(100), NOT NULL): e.g., "Delta Air Lines, Inc."
*   `callsign` (VARCHAR(50), NULL): e.g., "DELTA".
*   `headquarters_city` (VARCHAR(100), NULL): e.g., "Atlanta, GA".
*   `hub_airports` (Text, NULL): JSON list of primary hubs (`["ATL", "DTW", "MSP", "SLC", "JFK", "LAX"]`).
*   `provenance_class` (VARCHAR(50), default `'REAL_PUBLIC_DATA'`).
*   `created_at` (TIMESTAMPTZ, default UTC now).

#### 2. `airports`
Primary hub and spoke facilities referenced in operational data.
*   `airport_code` (PK, VARCHAR(10)): IATA airport code (`ATL`, `ORD`, `DFW`, `JFK`).
*   `airport_name` (VARCHAR(200), NOT NULL): e.g., "Hartsfield-Jackson Atlanta International Airport".
*   `city` (VARCHAR(100), NOT NULL).
*   `state` (VARCHAR(10), NOT NULL).
*   `provenance_class` (VARCHAR(50), default `'REAL_PUBLIC_DATA'`).

#### 3. `airline_market_metrics`
Capacity and traffic demand statistics directly extracted from BTS T-100 and SEC filings (reported source facts).
*   `metric_id` (PK, VARCHAR(120)): e.g., `MKT-DAL-2023-ASM`.
*   `airline_id` (FK to `airlines.airline_id`, VARCHAR(10), NOT NULL).
*   `source_id` (FK to `sources.source_id`, VARCHAR(100), NOT NULL).
*   `reporting_period` (VARCHAR(20), NOT NULL): Fixed to "CY2023", "2023-Q4".
*   `available_seat_miles` (NUMERIC(20, 2), NOT NULL): Reported capacity measure (ASMs in millions).
*   `revenue_passenger_miles` (NUMERIC(20, 2), NOT NULL): Reported traffic measure (RPMs in millions).
*   `passenger_enplanements` (BIGINT, NULL): Total enplaned passengers.
*   `departures_performed` (INTEGER, NULL): Completed scheduled flights.
*   `average_stage_length_miles` (INTEGER, NULL): Average flight distance.
*   `provenance_class` (VARCHAR(50), default `'REAL_PUBLIC_DATA'`).
*   `ingested_at` (TIMESTAMPTZ, default UTC now).
*   *Indexes:* `(airline_id, reporting_period)`, `source_id`.

*Note: Load Factor (`(revenue_passenger_miles / available_seat_miles) * 100`) is a calculated ratio and must NOT be labeled `REAL_PUBLIC_DATA`. It is computed deterministically in Python and stored in `provenance_records` with `provenance_class = 'DERIVED_DATA'`.*

#### 4. `airline_operational_metrics`
Flight schedule reliability and completion metrics from DOT ATCR (reported source facts).
*   `metric_id` (PK, VARCHAR(120)): e.g., `OPS-DAL-2023-A14`.
*   `airline_id` (FK to `airlines.airline_id`, VARCHAR(10), NOT NULL).
*   `source_id` (FK to `sources.source_id`, VARCHAR(100), NOT NULL).
*   `reporting_period` (VARCHAR(20), NOT NULL): Fixed to "CY2023".
*   `flights_scheduled` (INTEGER, NOT NULL): Reported scheduled flights.
*   `flights_cancelled` (INTEGER, NOT NULL): Reported cancelled flights.
*   `cancellation_rate_pct` (NUMERIC(6, 3), NOT NULL): Cancellation rate.
*   `on_time_arrival_pct` (NUMERIC(6, 2), NOT NULL): Flights arriving within 14 minutes of schedule (A14).
*   `mishandled_baggage_rate_per_1k` (NUMERIC(6, 3), NULL): Reports per 1,000 checked bags.
*   `involuntary_denied_boarding_per_10k` (NUMERIC(6, 3), NULL): Oversales bumping rate per 10k passengers.
*   `provenance_class` (VARCHAR(50), default `'REAL_PUBLIC_DATA'`).
*   `ingested_at` (TIMESTAMPTZ, default UTC now).

*Note: Where operational rates are calculated from base counts, they are additionally registered in `provenance_records` as `DERIVED_DATA`.*

#### 5. `airline_customer_metrics` (Authoritative Customer Submissions Schema)
Standardized customer complaint taxonomy from the official DOT July 5, 2024 Airline Consumer Submissions Data release (`DOT-ATCR-CY2023-SUBMISSIONS-20240705`).
*   `metric_id` (PK, VARCHAR(120)): e.g., `CUST-DAL-2023-ANNUAL`.
*   `airline_id` (FK to `airlines.airline_id`, VARCHAR(10), NOT NULL).
*   `source_id` (FK to `sources.source_id`, VARCHAR(100), NOT NULL): Fixed to `SRC-DOT-ATCR-CY2023-SUB` (Official Identifier: `DOT-ATCR-CY2023-SUBMISSIONS-20240705`).
*   `reporting_period` (VARCHAR(20), NOT NULL): Fixed to "CY2023".
*   `total_complaints` (INTEGER, NOT NULL): Total consumer submissions received by DOT against carrier (reported source fact, `REAL_PUBLIC_DATA`).
*   `flight_problems_complaints` (INTEGER, NULL): Delays, cancellations, misconnections (reported source fact).
*   `refund_complaints` (INTEGER, NULL): Refund disputes and ticketing delays (reported source fact).
*   `baggage_complaints` (INTEGER, NULL): Lost, damaged, delayed baggage submissions (reported source fact).
*   `customer_service_complaints` (INTEGER, NULL): Unsatisfactory service submissions (reported source fact).
*   `fares_ticketing_complaints` (INTEGER, NULL): Pricing and booking disputes (reported source fact).
*   `disability_complaints` (INTEGER, NULL): Accessibility and assistance grievances (reported source fact).
*   `reporting_notes` (TEXT, NOT NULL): Mandatory disclaimer: "DOT consumer submissions represent reported grievances filed with regulatory authorities, NOT statistically randomized general customer satisfaction or sentiment surveys. No causal relationship between operational metrics and grievances is established without formal empirical design."
*   `provenance_class` (VARCHAR(50), default `'REAL_PUBLIC_DATA'`): Stamped as real public data for reported source counts.
*   `ingested_at` (TIMESTAMPTZ, default UTC now).

*Distinction of Reported Facts vs. Calculated Rates:*
*   **Reported Source Facts (`REAL_PUBLIC_DATA`):** Raw submission counts (`total_complaints`, `flight_problems_complaints`, `refund_complaints`, `baggage_complaints`, `customer_service_complaints`, `fares_ticketing_complaints`, `disability_complaints`) are stored in `airline_customer_metrics` as `REAL_PUBLIC_DATA`.
*   **Calculated Grievance Rates (`DERIVED_DATA`):** Grievance rates per 100,000 enplanements (`complaint_rate_per_100k = (total_complaints / passenger_enplanements) * 100,000`) are computed deterministically in Python and stored in `provenance_records` with `provenance_class = 'DERIVED_DATA'`. They must **NEVER** be labeled as `REAL_PUBLIC_DATA`.

#### 6. `airline_financial_metrics` (Reported Facts Only)
Standardized carrier financial performance from SEC Form 10-K and BTS Form 41.
*   `metric_id` (PK, VARCHAR(120)): e.g., `FIN-DAL-2023-REV`.
*   `airline_id` (FK to `airlines.airline_id`, VARCHAR(10), NOT NULL).
*   `source_id` (FK to `sources.source_id`, VARCHAR(100), NOT NULL).
*   `fiscal_year` (INTEGER, NOT NULL): Fixed to 2023.
*   `operating_revenue_million` (NUMERIC(15, 2), NOT NULL): Reported consolidated revenue.
*   `passenger_revenue_million` (NUMERIC(15, 2), NOT NULL): Reported passenger ticketing revenue.
*   `other_revenue_million` (NUMERIC(15, 2), NULL): Cargo, loyalty, refinery, ancillary.
*   `operating_expense_million` (NUMERIC(15, 2), NOT NULL): Reported operating expenses.
*   `fuel_expense_million` (NUMERIC(15, 2), NOT NULL): Reported aircraft fuel expense.
*   `salaries_benefits_million` (NUMERIC(15, 2), NOT NULL): Reported labor expenditure.
*   `operating_income_million` (NUMERIC(15, 2), NOT NULL): Reported operating income (EBIT).
*   `net_income_million` (NUMERIC(15, 2), NOT NULL): Reported net income.
*   `available_seat_miles_million` (NUMERIC(20, 2), NULL): Reported capacity ASM in millions.
*   `provenance_class` (VARCHAR(50), default `'REAL_PUBLIC_DATA'`): Stamped as real public data.
*   `ingested_at` (TIMESTAMPTZ, default UTC now).

*Note: PRASM, CASM, CASM-Ex, Operating Margin, and Fuel Share are strictly calculated via Python arithmetic and persisted as `DERIVED_DATA` records in `provenance_records`.*

#### 7. `provenance_records` (Derived Metrics & Traceability Engine)
Architectural repository for all derived and calculated metrics across all airline domains, ensuring clear separation from raw reported source facts.
*   `provenance_id` (PK, VARCHAR(120)): e.g., `PRV-DERIVED-DAL-2023-CASM`.
*   `record_type` (VARCHAR(50), NOT NULL): `'DERIVED_METRIC'`.
*   `entity_type` (VARCHAR(50), NOT NULL): `'AIRLINE'`.
*   `entity_id` (VARCHAR(50), NOT NULL): e.g., `'DAL'`.
*   `metric_name` (VARCHAR(100), NOT NULL): e.g., `'CASM'`, `'PRASM'`, `'CASM_EX_FUEL'`, `'OPERATING_MARGIN'`, `'FUEL_EXPENSE_SHARE'`, `'LOAD_FACTOR'`, `'COMPLAINT_RATE_PER_100K'`.
*   `derived_value` (NUMERIC(15, 4), NOT NULL): Mathematically calculated numeric value.
*   `unit` (VARCHAR(30), NOT NULL): e.g., `'cents_per_asm'`, `'percent'`, `'rate_per_100k'`.
*   `calculation_formula` (TEXT, NOT NULL): Exact arithmetic expression, e.g., `"(operating_expense_million / available_seat_miles_million) * 100"`.
*   `input_record_ids` (JSONB, NOT NULL): Array of FK IDs to `airline_financial_metrics`, `airline_market_metrics`, `airline_operational_metrics`, or `airline_customer_metrics` records supplying input variables.
*   `source_lineage` (JSONB, NOT NULL): Array of official source citations and identifiers underpinning input records.
*   `provenance_class` (VARCHAR(50), NOT NULL, default 'DERIVED_DATA'): Explicitly stamped as derived data. Never labeled as REAL_PUBLIC_DATA.
*   `created_at` (TIMESTAMPTZ, default UTC now).

#### 8. `decision_simulations` (Deterministic Scenario Engine Ledger)
*   `simulation_id` (PK, VARCHAR(120)): e.g., `SIM-DAL-CAPACITY-001`.
*   `decision_id` (FK to `decisions.decision_id`, VARCHAR(100), NOT NULL).
*   `option_id` (VARCHAR(100), NOT NULL): e.g., `'OPTION-CAPACITY-EXPANSION'`.
*   `scenario_name` (VARCHAR(120), NOT NULL).
*   `input_parameters` (JSONB, NOT NULL): Baseline facts, capacity_change_pct, passenger_volume_change_pct, fuel_cost_change_pct, operating_expense_change_pct, customer_service_operating_spend_billion (converted via `* 1000` into million-dollar baseline unit).
*   `simulated_metrics` (JSONB, NOT NULL): Simulated ASM, Simulated RPM, Simulated Load Factor, Simulated Passenger Revenue, Simulated Other Revenue, Simulated Total Revenue, Simulated Fuel, Non-Fuel Opex, Simulated Total Operating Expense, Simulated Operating Income, Simulated Operating Margin.
*   `delta_metrics` (JSONB, NOT NULL): Absolute and percentage deltas from baseline.
*   `provenance_classification` (VARCHAR(50), NOT NULL, default 'SIMULATION_ASSUMPTION'): Explicitly stamps inputs and simulated projections as simulation assumptions.
*   `executed_by` (VARCHAR(50), NOT NULL): `'DETERMINISTIC_PYTHON_ENGINE'`.
*   `executed_at` (TIMESTAMPTZ, default UTC now).

#### 9. `knowledge_base_exports` (Canonical CSV Manifest Registry)
*   `export_id` (PK, VARCHAR(120)): e.g., `KB-EXP-2023-AIRLINE-v1`.
*   `filename` (VARCHAR(255), NOT NULL): `'airline_knowledge_base.csv'`.
*   `record_count` (INTEGER, NOT NULL).
*   `sha256_hash` (VARCHAR(64), NOT NULL): Cryptographic digest for end-to-end verification.
*   `exported_by` (VARCHAR(100), NOT NULL): User ID / Role (ADMIN required).
*   `exported_at` (TIMESTAMPTZ, default UTC now).

---

## 10. Customer Behavior Intelligence Design (DOT ATCR & Submissions)

### 10.1 Strict Prohibition on Causal Claims
A critical scientific and governance directive in InsightEngine is the absolute prevention of unsubstantiated causal claims in analytical outputs.
*   **Mandatory Replacements:** Any wording suggesting that *"Operational reliability investments directly influence the frequency of formal grievances"* or *"Improved on-time performance caused consumer complaints to plummet"* is **strictly forbidden**.
*   **Approved Scientific Framing:** Agents must state:
    > *"Operational reliability metrics may be associated with customer grievance patterns and can be investigated as a potential relationship."*
*   **Explicit Epistemological Distinctions:**
    1.  **Observational Status:** DOT Air Travel Consumer Report data establishes observed operational performance (on-time rate, cancellations, baggage mishandling) and consumer submission volumes. It does **NOT** establish causal relationships by itself.
    2.  **Grievance Metric vs. Satisfaction:** Regulatory consumer submissions represent formal escalations of severe grievances by motivated travelers. They do **NOT** equal general customer satisfaction, consumer sentiment, or brand loyalty across the entire traveling public.
    3.  **No Causal Generation Without Valid Design:** In the absence of an econometric quasi-experimental design (e.g., difference-in-differences, instrumental variables), agents must describe all patterns as observational associations, correlations, or potential interactions.

### 10.2 Dual Official DOT Source Integration for CY2023
The Customer Agent must NOT assume the December 2023 ATCR alone contains the full detailed CY2023 complaint taxonomy. Instead, it ingests and synthesizes two distinct, official DOT datasets:

#### Source A: DOT December 2023 / Full-Year 2023 Air Travel Consumer Report (ATCR)
*   **Core Role:** Operational service-quality metrics and airline rank standings.
*   **Ingested Indicators:**
    *   Systemwide on-time arrival percentage (A14: flights arriving within 14 minutes of schedule).
    *   Flight cancellation rates (percentage of scheduled operations cancelled).
    *   Mishandled baggage rates (number of mishandled baggage reports per 1,000 checked bags).
    *   Involuntary denied boarding rates (oversales bump rate per 10,000 enplaned passengers).
    *   Tarmac delay incidents (domestic flights delayed on tarmac >3 hours).

#### Source B: Official DOT July 5, 2024 Consumer Submissions Release
*   **Title:** *Air Travel Consumer Report: June-December 2023, Full Year 2023 Airline Consumer Submissions Data*.
*   **Official Identifier:** `DOT-ATCR-CY2023-SUBMISSIONS-20240705`.
*   **Official Primary URL:** `https://www.transportation.gov/briefing-room/air-travel-consumer-report-june-december-2023-full-year-2023-airline-consumer`.
*   **Core Role:** Comprehensive consumer grievance volume and category breakdown.
*   **Ingested Indicators:**
    *   Total annual consumer submissions against U.S. reporting operating carriers (exact volume extracted from verified source download during Phase 1).
    *   Carrier-specific annual submission volumes and submission rates per 100,000 enplanements.
    *   Detailed grievance taxonomy:
        *   **Flight Problems:** Cancellations, delays, missed connections.
        *   **Refunds:** Denial, delay, or dispute regarding cash refunds or flight credits.
        *   **Baggage:** Lost, damaged, delayed personal luggage.
        *   **Customer Service:** Demeanor, communication, or handling by airline personnel.
        *   **Reservation, Ticketing, Boarding:** Technical booking issues, check-in failures, seating disputes.
        *   **Fares:** Pricing anomalies, fee transparency disputes.
        *   **Disability:** Wheelchair assistance failures, service animal disputes, accessibility barriers.
        *   **Advertising & Discrimination:** Promotional disputes and civil rights submissions.
    *   *(Note: All category totals and shares are planning targets only; authoritative factual production values are extracted strictly from verified source downloads during Phase 1 ingestion.)*

### 10.3 Qualitative Context: High-Yield Customer Loyalty & Premium Segments (Evidence Requirements)
To supplement regulatory metrics, the Customer Agent ingests qualitative evidence from verified official SEC Form 10-K filings (Item 1 & Item 7, `SRC-SEC-DAL-2023-10K`). This domain enforces strict evidence extraction requirements:
*   **Disclosed Premium Revenue Information:** Extract Delta's disclosed premium revenue information (Delta One, First Class, Delta Premium Select, Comfort+) and reported segment trends from the verified FY2023 10-K (`SRC-SEC-DAL-2023-10K`).
*   **Disclosed Loyalty & Co-Brand Economics:** Extract disclosed loyalty-program (SkyMiles) and co-brand credit card remuneration economics from the verified FY2023 10-K (`SRC-SEC-DAL-2023-10K`).
*   **Disclosed Corporate & High-Yield Customer Information:** Extract disclosed corporate travel recovery and high-yield customer contract information from the verified FY2023 10-K (`SRC-SEC-DAL-2023-10K`).
*   **Zero Hardcoded Facts Rule:** No numeric value may be inserted until Phase 1 source verification and extraction from the downloaded SEC filing.
*   **Non-Causal Guardrail:** Do not state that a factor "drives" customer preference unless the primary source explicitly and verifiably supports that exact wording.
*   **Epistemological Framing:** Treat all such disclosures strictly as company-disclosed positioning or observed evidence, not as independently established real-world causation.

---

## 11. Market Intelligence Design

### 11.1 Post-Pandemic Airline Market Context (CY2023)
The Market Intelligence Agent analyzes industry-wide demand patterns and macro-operating conditions using official SEC 10-Ks and BTS publications:
*   **Demand Recovery Dynamics:** Rebound in domestic leisure volume followed by accelerating international transatlantic and transpacific demand recovery during 2023.
*   **Corporate Travel Trajectory:** Gradual stabilization of business travel, exhibiting hybrid booking patterns (blended business and leisure travel / "bleisure").
*   **Capacity Constraints:** Industry-wide supply constraints limiting aggressive capacity deployment, including:
    *   Air Traffic Control (ATC) staffing bottlenecks, particularly within the Northeast U.S. corridor.
    *   OEM commercial aircraft delivery delays (Boeing 737 MAX, Boeing 787, Airbus A321neo).
    *   Pilot and aviation maintenance technician training pipeline limitations.
    *   Geopolitical route reconfigurations and airspace restrictions.

### 11.2 Competitive Pricing & Revenue Environment
*   **Yield Trends:** Passenger yield fluctuations following post-pandemic peak pent-up demand into normalized seasonal patterns.
*   **Cost Headwinds:** Significant inflationary unit cost pressures (CASM-Ex) driven by ratified multi-year collective bargaining agreements with pilot and ground workforces, airport facility rate hikes, and landing fee increases.

---

## 12. Competitor Intelligence Design (Multi-Source Matrix)

### 12.1 Multi-Source Competitor Benchmarking Matrix
Competitor Intelligence synthesizes SEC 10-K financial disclosures, DOT ATCR service rankings, and BTS Form 41 operational filings across the Big Three legacy network carriers:

| Benchmarking Dimension | Delta Air Lines (DAL) | United Airlines (UAL) | American Airlines (AAL) | Primary Source Validation |
| :--- | :--- | :--- | :--- | :--- |
| **Consolidated Revenue** | Reported Fact | Reported Fact | Reported Fact | SEC 10-K (Item 8) (`SRC-SEC-DAL-2023-10K`, `SRC-SEC-UAL-2023-10K`, `SRC-SEC-AAL-2023-10K`) |
| **Operating Income (EBIT)** | Reported Fact | Reported Fact | Reported Fact | SEC 10-K (Item 8) (`SRC-SEC-DAL-2023-10K`, `SRC-SEC-UAL-2023-10K`, `SRC-SEC-AAL-2023-10K`) |
| **Operating Margin (%)** | Calculated Derived | Calculated Derived | Calculated Derived | Python Arithmetic (`DERIVED_DATA`) |
| **PRASM (cents/ASM)** | Calculated Derived | Calculated Derived | Calculated Derived | Python Arithmetic (`DERIVED_DATA`) |
| **CASM (cents/ASM)** | Calculated Derived | Calculated Derived | Calculated Derived | Python Arithmetic (`DERIVED_DATA`) |
| **CASM-Ex (cents/ASM)** | Calculated Derived | Calculated Derived | Calculated Derived | Python Arithmetic (`DERIVED_DATA`) |
| **On-Time Arrival (A14 %)** | Reported Fact | Reported Fact | Reported Fact | DOT Dec 2023 ATCR (`SRC-DOT-ATCR-CY2023-DEC`) |
| **Cancellation Rate (%)** | Reported Fact | Reported Fact | Reported Fact | DOT Dec 2023 ATCR (`SRC-DOT-ATCR-CY2023-DEC`) |
| **Mishandled Baggage Rate** | Reported Fact | Reported Fact | Reported Fact | DOT Dec 2023 ATCR (`SRC-DOT-ATCR-CY2023-DEC`) |
| **Customer Submission Rate** | Reported Fact | Reported Fact | Reported Fact | DOT July 5, 2024 Release (`SRC-DOT-ATCR-CY2023-SUB`) |
| **Fleet / Hub Footprint** | Reported Fact | Reported Fact | Reported Fact | SEC 10-K (Item 1 & Item 2) (`SRC-SEC-DAL-2023-10K`, `SRC-SEC-UAL-2023-10K`, `SRC-SEC-AAL-2023-10K`) |

---

## 13. Financial Analysis & Arithmetic Separation Design

### 13.1 Clear Architecture: Reported Facts vs. Derived Ratios
InsightEngine enforces a clean separation of concerns between raw reported financial figures and computed financial ratios:
1.  **Reported Source Facts (`REAL_PUBLIC_DATA`):**
    *   Stored exclusively in `airline_financial_metrics`.
    *   Fields: `operating_revenue_million`, `passenger_revenue_million`, `other_revenue_million`, `operating_expense_million`, `fuel_expense_million`, `salaries_benefits_million`, `operating_income_million`, `net_income_million`, `available_seat_miles`.
    *   Values are extracted verbatim from Item 8 Consolidated Statements of Operations and Item 7 Selected Operating Data.
2.  **Derived Financial Metrics (`DERIVED_DATA`):**
    *   Must **NEVER** be labeled as `REAL_PUBLIC_DATA`.
    *   Calculated dynamically or persisted into `provenance_records` with full equation lineage, input record pointers, and execution timestamp.

### 13.2 Deterministic Arithmetic Formulations
All ratios are calculated using exact mathematical formulas executed in Python:
*   **PRASM (Passenger Revenue per Available Seat Mile):**
    `PRASM = (passenger_revenue_million / available_seat_miles_million) * 100` (cents per ASM)
*   **CASM (Cost per Available Seat Mile):**
    `CASM = (operating_expense_million / available_seat_miles_million) * 100` (cents per ASM)
*   **CASM-Ex (CASM Excluding Aircraft Fuel):**
    `CASM-Ex = ((operating_expense_million - fuel_expense_million) / available_seat_miles_million) * 100` (cents per ASM)
*   **Operating Margin:**
    `Operating Margin (%) = (operating_income_million / operating_revenue_million) * 100`
*   **Fuel Expense Share:**
    `Fuel Share (%) = (fuel_expense_million / operating_expense_million) * 100`

---

## 14. Deterministic Simulation Engine Design & Decoupled Revenue Model

### 14.1 Revenue Model Decoupled From Automatic Capacity-to-Revenue Conversion
In previous retail simulations, capacity adjustments directly converted into top-line revenue gains. In commercial aviation, adding available seat miles does **NOT** automatically produce revenue unless passenger demand fills those seats at acceptable yields.

InsightEngine implements a mathematically rigorous simulation engine that explicitly decouples capacity expansion from revenue creation:

#### Supply & Capacity Formulation:
`Simulated ASM = Base ASM * (1 + capacity_change_pct / 100)`

#### Passenger Demand & Utilization Formulation:
`Simulated RPM = Base RPM * (1 + passenger_volume_change_pct / 100)`  
`Simulated Load Factor (%) = (Simulated RPM / Simulated ASM) * 100`

#### Revenue Generation Formulation:
`Simulated Passenger Revenue = Base Passenger Revenue * (1 + passenger_volume_change_pct / 100)`  
`Simulated Other Revenue = Base Other Revenue unless explicitly modeled`  
`Simulated Total Revenue = Simulated Passenger Revenue + Simulated Other Revenue`

*Important Economic Guardrail:* Capacity changes affect supply and utilization metrics (ASM and Load Factor). Capacity changes do **NOT** automatically inflate revenue without an explicitly defined, evidence-grounded passenger volume or yield assumption.

#### Expense & Profitability Formulation:
`Simulated Fuel Expense = Base Fuel * (1 + capacity_change_pct / 100) * (1 + fuel_cost_change_pct / 100)`  
`Non-Fuel Opex = (Base Opex - Base Fuel) * (1 + operating_expense_change_pct / 100) + (customer_service_operating_spend_billion * 1000)`  
`Simulated Operating Expense = Simulated Fuel Expense + Non-Fuel Opex`  
`Simulated Operating Income = Simulated Total Revenue - Simulated Operating Expense`  
`Simulated Operating Margin (%) = (Simulated Operating Income / Simulated Total Revenue) * 100`

### 14.2 Simulation Input Parameter Schema
*   `capacity_change_pct` (Float): Percentage change in scheduled ASM (e.g., `+5.0%`, `0.0%`).
*   `passenger_volume_change_pct` (Float): Percentage change in passenger traffic RPM (e.g., `+2.0%`, `+1.5%`).
*   `fuel_cost_change_pct` (Float): Percentage change in average jet fuel price per gallon (e.g., `0.0%`, `+10.0%`).
*   `operating_expense_change_pct` (Float): Percentage change in non-fuel base operating costs (e.g., `+2.5%`).
*   `customer_service_operating_spend_billion` (Float): Dedicated incremental spend on reliability and service in billions (converted to millions in Opex formulation via `customer_service_operating_spend_billion * 1000`, e.g., `$0.500B` = `$500M`).

---

## 15. Strategic Recommendation Engine & Option Guardrails

### 15.1 Options as Evaluative Hypotheses, Not Established Facts
The Strategic Decision Engine evaluates distinct strategic options. Under InsightEngine governance:
*   Strategic options (e.g., "Aggressive Capacity Expansion" vs. "Operational Reliability & Premium Experience") are defined as **evaluative hypotheses** or strategic scenarios.
*   Strategic options must **NEVER** be cited as empirical evidence or factual truths.
*   Agents must evaluate options strictly through the synthesis of:
    1.  Empirical multi-source evidence (SEC 10-K, DOT ATCR, BTS Form 41).
    2.  Deterministic simulation outputs with explicit parametric sensitivities.
    3.  Risk matrices reflecting supply-chain constraints, labor contracts, and fuel volatility.

### 15.2 No Hardcoded "Winning" Option
The platform must not contain predetermined or hardcoded winning recommendations. The recommendation synthesis must be an emergent, traceable result of agent deliberation and sensitivity analysis against grounded source metrics.

---

## 16. Demonstration Decision Specification & Status Guardrails

### 16.1 Target Demonstration Decision
*   **Decision Title:** Priority Capital Allocation: Capacity Growth vs. Operational Reliability & Customer Experience.
*   **Focal Entity:** Delta Air Lines, Inc. (DAL).
*   **Temporal Scope:** FY2023 / CY2023 Baseline with FY2024-2025 Planning Horizon.
*   **Target Core Question:** *"Should Delta Air Lines prioritize capacity expansion or operational reliability and customer experience improvements to strengthen its competitive position?"*

### 16.2 Runtime Status Guardrails
*   In demonstration scripts or seed configs, decision statuses must reflect genuine lifecycle state:
    *   `DRAFT` / `IN_ANALYSIS` during deliberation.
    *   `COMPLETED` only when full evidence synthesis, simulation execution, and provenance verification succeed.
    *   `INSUFFICIENT_EVIDENCE` if mandatory sources or metrics are missing.
    *   `FAILED` if calculation or integrity checks fail.
*   The final strategic recommendation output is a **demonstration target outcome**, not an arbitrary mock state.

---

## 17. Canonical Knowledge Base CSV Export Specification

### 17.1 Complete 21-Column Canonical Schema
Every row exported to `airline_knowledge_base.csv` strictly adheres to the standard 21-column layout:

1.  `record_id` (VARCHAR(120), Unique identifier, e.g., `FIN-DAL-2023-REV`)
2.  `record_type` (`STRUCTURED_METRIC` | `DERIVED_METRIC` | `DOCUMENT_CHUNK` | `SIMULATION`)
3.  `industry` (Constant: `airline`)
4.  `company` (e.g., `Delta Air Lines`, `United Airlines`, `American Airlines`)
5.  `domain` (`financial` | `operational` | `customer` | `market`)
6.  `metric_name` (e.g., `operating_revenue`, `prasm`, `on_time_arrival_pct`, `chunk_text`)
7.  `source_id` (e.g., `SRC-SEC-DAL-2023-10K`)
8.  `document_id` (e.g., `DOC-SEC-DAL-10K-2023`)
9.  `source_name` (e.g., `Delta Air Lines FY2023 Form 10-K`)
10. `source_type` (`SEC_FILING` | `REGULATORY_REPORT` | `STATISTICAL_DATABASE`)
11. `official_source_url` (Direct, authoritative URL)
12. `official_identifier` (SEC Accession, DOT Report ID, BTS Table ID)
13. `source_publication_date` (ISO-8601: `YYYY-MM-DD`)
14. `reporting_period` (e.g., `FY2023`, `CY2023`)
15. `page` (Page number or section identifier)
16. `citation` (Formal professional citation)
17. `provenance` (`REAL_PUBLIC_DATA` | `DERIVED_DATA` | `SIMULATION_ASSUMPTION`)
18. `content_hash` (SHA-256 digest of underlying source chunk or reported metric string)
19. `text_or_value` (Verbatim textual excerpt or exact numeric value)
20. `unit` (e.g., `USD_millions`, `cents_per_asm`, `percent`, `text`)
21. `created_at` (ISO-8601 UTC timestamp)

### 17.2 Clear CSV Provenance Distinctions
*   `STRUCTURED_METRIC` -> **`REAL_PUBLIC_DATA`** (PostgreSQL only, no vector)
*   `DERIVED_METRIC` -> **`DERIVED_DATA`** (PostgreSQL calculation records only, no vector)
*   `DOCUMENT_CHUNK` -> **`REAL_PUBLIC_DATA`** (PostgreSQL + Qdrant point)
*   `SIMULATION` -> **`SIMULATION_ASSUMPTION`** (PostgreSQL `decision_simulations` only, no Qdrant vector)
*   **Strict Rule:** Never label calculated results or derived metrics as `REAL_PUBLIC_DATA`.

---

## 18. CSV Export API Endpoint & Admin-Only RBAC Design

### 18.1 Endpoint Specification
*   **Route:** `GET /api/v1/knowledge-base/export`
*   **Query Parameters:**
    *   `industry` (Optional, defaults to active domain: `airline`)
    *   `format` (Optional, defaults to `csv`)
*   **Response:** File download stream (`Content-Type: text/csv`, `Content-Disposition: attachment; filename="airline_knowledge_base.csv"`).

### 18.2 Strict Admin-Only Role-Based Access Control (RBAC)
*   **Security Requirement:** The canonical CSV export provides an exhaustive dump of the enterprise knowledge base. It must be protected behind strict authentication and authorization.
*   **Access Policy:** Only users with `role: "ADMIN"` or valid system admin API tokens may execute this endpoint.
*   **Non-Admin Rejection:** Any request from standard analytical users or unauthenticated callers must return `403 Forbidden` (`{"error": "Access denied: Administrator role required to export canonical knowledge base"}`).
*   **Audit Logging:** Every export invocation is logged in `audit_events` with user ID, IP address, timestamp, record count, and file SHA-256 hash.

---

## 19. CSV Reproducibility & Cryptographic Integrity

### 19.1 Deterministic Export Sorting
To guarantee bit-level cryptographic reproducibility, the export query enforces deterministic sort order:
```sql
SELECT ... FROM canonical_knowledge_view
ORDER BY domain ASC, company ASC, record_type ASC, metric_name ASC, record_id ASC;
```

### 19.2 Cryptographic Verification Procedure
1.  Upon completing ingestion and derivation, the export script generates `airline_knowledge_base.csv`.
2.  Computes SHA-256 digest: `sha256sum data/airline_knowledge_base.csv`.
3.  Persists digest in `knowledge_base_exports` and test assertion fixtures.
4.  Subsequent exports on the same dataset yield identical SHA-256 checksums.

---

## 20. Verifiable Source Manifest Specification

### 20.1 Official Primary Source Registry
Every document in the Airline Domain Knowledge Base is an authentic, publicly verifiable regulatory or statistical release:

| Source ID | Primary Source Name | Official Organization | Official Source URL (Primary Retrieval) | Official Identifier | Publication Date | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SRC-SEC-DAL-2023-10K` | Delta Air Lines FY2023 Form 10-K | U.S. SEC | `https://www.sec.gov/Archives/edgar/data/27904/000002790424000003/dal-20231231.htm` | `0000027904-24-000003` | Feb 12, 2024 | `PLANNED` |
| `SRC-SEC-UAL-2023-10K` | United Airlines FY2023 Form 10-K | U.S. SEC | `https://www.sec.gov/Archives/edgar/data/100517/000010051724000027/ual-20231231.htm` | `0000100517-24-000027` | Feb 29, 2024 | `PLANNED` |
| `SRC-SEC-AAL-2023-10K` | American Airlines FY2023 Form 10-K | U.S. SEC | `https://www.sec.gov/Archives/edgar/data/6201/000000620124000010/aal-20231231.htm` | `0000006201-24-000010` | Feb 21, 2024 | `PLANNED` |
| `SRC-DOT-ATCR-CY2023-DEC` | Air Travel Consumer Report: Dec 2023 / FY2023 | U.S. DOT OACP | `https://www.transportation.gov/airconsumer/air-travel-consumer-reports` | `DOT-OST-OACP-ATCR-CY2023-ANNUAL` | Official 2024 Release | `PLANNED` |
| `SRC-DOT-ATCR-CY2023-SUB` | Full Year 2023 Airline Consumer Submissions Data | U.S. DOT OACP | `https://www.transportation.gov/briefing-room/air-travel-consumer-report-june-december-2023-full-year-2023-airline-consumer` | `DOT-ATCR-CY2023-SUBMISSIONS-20240705` | July 5, 2024 | `PLANNED` |
| `SRC-BTS-T100-CY2023` | BTS TranStats T-100D Market & Segment Data | U.S. BTS | `https://www.transtats.bts.gov/` | `BTS-TRANSTATS-T100D-2023` | 2024 Verified Release | `PLANNED` |
| `SRC-BTS-FORM41-CY2023` | BTS Form 41 Carrier Financial Schedules P-1.2 & P-5.2 | U.S. BTS | `https://www.bts.gov/oai/financial-data` | `BTS-FORM41-SCHED-P12-P52-2023` | 2024 Verified Release | `PLANNED` |

*Note on Status: All sources are marked `PLANNED` during Phase 0. No source is marked `INGESTED` prior to Phase 1 verified download.*  
*Secondary Browse URLs: SEC company search browse URLs are retained in source metadata for interactive navigation, but exact filing URLs serve as primary retrieval endpoints.*

---

## 21. Authenticity & Verification Protocols

### 21.1 Mandatory Authenticity Rule
All pipeline components must uphold the Mandatory Authenticity Rule:
*   **Zero Synthetic Generation:** No synthetic, mock, or hallucinated facts, filings, or metrics may ever enter PostgreSQL or Qdrant.
*   **Exact Verification:** Every document must have a real public URL, official accession/report number, and verifiable SHA-256 hash.
*   **Illustrative Targets Disclaimer:** All financial numbers and metrics cited in planning documentation are illustrative planning targets. During implementation, values MUST be extracted directly from the actual downloaded official sources. No metric may be hardcoded merely because it appears in the plan.

---

## 22. Gemini Embedding Cost & Volume Control

### 22.1 Strict Chunking & Vector Budget
*   **Embedding Model:** Google Gemini `gemini-embedding-2` (768 dimensions, Cosine distance).
*   **Collection Name:** `enterprise_knowledge_base` (the new active airline collection to be created if absent, with `industry="airline"` payload isolation; `walmart_knowledge_base` preserved unchanged).
*   **Vector Volume Cap:**
    *   Delta 10-K: ~150-200 curated chunks.
    *   United 10-K: ~150-200 curated chunks.
    *   American 10-K: ~150-200 curated chunks.
    *   DOT Reports: ~75-100 narrative chunks.
    *   BTS Summary: ~30-50 narrative chunks.
    *   **Total Budget:** ~550 to 750 vector chunks.
    *   **Estimated Embedding Cost:** < $0.05 USD total.

---

## 23. Specialist Agent Prompt & Grounding Refactoring

### 23.1 Prompt Refactoring Requirements
The four specialist agents (`market_agent.py`, `competitor_agent.py`, `customer_agent.py`, `financial_agent.py`) and the strategic synthesis coordinator (`orchestrator.py` / `decision_engine.py`) are refactored to:
1.  Query the dual-path retrieval layer using `industry="airline"`.
2.  Adhere strictly to the Customer Agent non-causal directive:
    *"Operational reliability metrics may be associated with customer grievance patterns and can be investigated as a potential relationship. DOT data establishes observed operational and submission metrics, NOT causality. Submissions do NOT equal general customer satisfaction."*
3.  Report financial ratios as derived calculations, citing underlying reported values and arithmetic formulas.
4.  Execute simulations using the decoupled revenue model where capacity adjustments do not automatically inflate revenue.

---

## 24. Demonstration State Management & Active Demo Transition

### 24.1 Clean Demonstration Switcher
*   InsightEngine implements an environment-level active demo configuration: `ACTIVE_DEMO_DOMAIN=airline` (with fallback to `retail`).
*   The UI dashboard dynamically binds to the active domain, displaying Delta Air Lines, United Airlines, and American Airlines metrics when set to `airline`.
*   Walmart legacy data remains completely intact in PostgreSQL and Qdrant under `domain="retail"` / `company="Walmart"`.

---

## 25. Automated Test Suite Expansion

### 25.1 Verification Test Matrix
Implementation of Phase 1-5 will include a comprehensive test suite in `tests/test_airline_domain/`:
*   `test_manifest_verification.py`: Verifies exact URLs, accession numbers, and SHA-256 hashes of the 7 canonical downloaded sources (`SRC-SEC-DAL-2023-10K`, `SRC-SEC-UAL-2023-10K`, `SRC-SEC-AAL-2023-10K`, `SRC-DOT-ATCR-CY2023-DEC`, `SRC-DOT-ATCR-CY2023-SUB`, `SRC-BTS-T100-CY2023`, `SRC-BTS-FORM41-CY2023`).
*   `test_dual_path_retrieval.py`: Tests that hybrid queries retrieve appropriate structured facts from Postgres and semantic context from Qdrant.
*   `test_customer_agent_non_causal.py`: Asserts that Customer Agent outputs contain no causal assertions between reliability and grievances.
*   `test_simulation_revenue_decoupled.py`: Asserts that changing `capacity_change_pct` without changing `passenger_volume_change_pct` alters ASM and Load Factor, but does NOT inflate Passenger Revenue.
*   `test_financial_provenance_separation.py`: Asserts that reported values are `REAL_PUBLIC_DATA` and ratios (PRASM, CASM, Operating Margin) are `DERIVED_DATA`.
*   `test_csv_export_rbac.py`: Tests that standard users receive `403 Forbidden` and Admins receive valid 21-column CSV with deterministic SHA-256 hash.

---

## 26. Non-Regression & Security Safeguards

### 26.1 System Protection Protocols
1.  **Walmart Isolation:** No Walmart tables, views, or vector points are deleted or overwritten.
2.  **API Compatibility:** All existing `/api/v1/` endpoints maintain backward compatibility.
3.  **RBAC Enforcement:** Export endpoints enforce admin role verification.
4.  **Audit Trail:** All simulation and export events write immutable audit records.

---

## 27. Final Validation Checklist

Prior to signing off Phase 0 and proceeding to implementation, verify:
- [x] Exact SEC filing URLs match accession numbers (`dal-20231231.htm` -> `0000027904-24-000003`, `ual-20231231.htm` -> `0000100517-24-000027`, `aal-20231231.htm` -> `0000006201-24-000010`).
- [x] Hash verification protocol defined; actual source SHA-256 verification remains a Phase 1 gate.
- [x] No hardcoded financial facts in architecture; all numbers in plan marked illustrative planning targets.
- [x] Customer agent explicitly barred from producing causal claims from observational DOT data.
- [x] Capacity simulation decoupled: capacity changes affect supply/utilization, NOT automatically top-line revenue without explicit demand/yield assumption.
- [x] Financial provenance strictly separated: reported facts = `REAL_PUBLIC_DATA`, ratios (PRASM/CASM/CASM-Ex/Margin) = `DERIVED_DATA`.
- [x] CSV export schema enforces 21 standard columns and matches underlying source/calculation type.
- [x] Source manifest statuses strictly set to `PLANNED` during Phase 0.
- [x] Dual DOT source design for CY2023 (Dec 2023 ATCR + July 5, 2024 Consumer Submissions Data) specified.
- [x] CSV export restricted to ADMIN role with audit logging.
- [x] Qdrant `enterprise_knowledge_base` defined as new active airline collection (created if absent) with payload isolation (`industry='airline'`), preserving `walmart_knowledge_base` unchanged.
- [x] Target decision and options framed as evaluative hypotheses without hardcoded winners.
- [x] Demonstration decision status guardrails (`COMPLETED`, `INSUFFICIENT_EVIDENCE`, `FAILED`) defined.
- [x] Zero code modifications executed during Phase 0.
- [x] Zero database modifications executed during Phase 0.
- [x] Zero sources downloaded during Phase 0.
- [x] Legacy Walmart data completely untouched.

---

## 28. Post-Implementation Report Specification

Upon completion of subsequent implementation phases (Phases 1-5), an automated Post-Implementation Report will be generated documenting:
1.  Complete list of downloaded sources, official URLs, accessions, and verified SHA-256 hashes across all 7 canonical source IDs (`SRC-SEC-DAL-2023-10K`, `SRC-SEC-UAL-2023-10K`, `SRC-SEC-AAL-2023-10K`, `SRC-DOT-ATCR-CY2023-DEC`, `SRC-DOT-ATCR-CY2023-SUB`, `SRC-BTS-T100-CY2023`, `SRC-BTS-FORM41-CY2023`).
2.  Exact record counts ingested into PostgreSQL tables.
3.  Exact chunk count and embedding tokens consumed in Qdrant.
4.  Cryptographic SHA-256 hash of the generated `airline_knowledge_base.csv`.
5.  Automated test suite execution results (100% pass rate).
6.  Confirmation of Walmart data preservation and isolation.

---

## 29. Important Execution Rule & Approval Gate

> ### MANDATORY EXECUTION RULE
> **PHASE 0 ARCHITECTURE & PLANNING: COMPLETE & SIGNED OFF.**  
> **PHASE 1 IMPLEMENTATION (SOURCE ACQUISITION & AUTHENTICITY VERIFICATION): FORMALLY AUTHORIZED BY USER.**  
> **CURRENT STATUS: PHASE 1 IN PROGRESS. Executing source downloads, SHA-256 integrity verification, and database schema migrations.**

