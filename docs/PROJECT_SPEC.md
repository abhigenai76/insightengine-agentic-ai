# Project Specification

## 1. Overview

**InsightEngine: An Enterprise Decision Intelligence Platform using Agentic AI and RAG** is the final-year major project. It implements StrategOS AI, a decision-support platform that helps decision-makers analyze business scenarios with public Walmart-domain information, a unified Retrieval-Augmented Generation (RAG) knowledge base, specialized AI agents, structured data, and explainable recommendations.

The product provides analysis and recommendations, not autonomous execution. Its Strategy Simulation capability is a controlled what-if feature within the wider platform.

## 2. Goals

- Convert a business objective or scenario into a traceable decision workflow.
- Retrieve relevant public Walmart, market, product, customer, financial, and competitor evidence from one shared knowledge base.
- Coordinate specialized agent analysis under a CEO Planning Agent.
- Produce an Executive Decision Report that explains evidence, assumptions, limitations, risks, alternatives, and confidence without exposing chain-of-thought.
- Compare hypothetical strategies through deterministic, sandboxed simulation calculations.
- Make data lineage and the difference between facts, derivations, synthetic test data, and assumptions explicit.

## 3. Non-goals

- Operating Walmart systems or executing business actions.
- Claiming access to non-public Walmart internal data.
- Treating simulation output as observed fact or a guaranteed forecast.
- Core use of traditional ML forecasting/classification libraries or models (LSTM, XGBoost, Random Forest, Prophet, TensorFlow, PyTorch).
- Separate databases or knowledge bases per agent.

## 4. Intended users

- Executive or business decision-maker: submits a decision question and reviews a report.
- Analyst: curates approved public sources, reviews evidence, and configures scenarios within authorization.
- Administrator: manages users, roles, tenants/organizations, source policies, and audit review.

## 5. Core workflow

1. An authorized user supplies an objective/scenario, target product/category and market, current and proposed values, time horizon, constraints, and risk preference.
2. The CEO Planning Agent validates/clarifies the request, decomposes work, selects specialized agents, and coordinates their execution.
3. Specialists retrieve role-relevant evidence from the shared Walmart Enterprise Knowledge Base and return structured evidence-backed findings.
4. The Finance Analysis Agent delegates all financial arithmetic to deterministic backend services.
5. Where requested, the simulation service creates an isolated scenario snapshot and deterministically compares strategies.
6. The Recommendation Agent reconciles agreements/conflicts and generates a bounded, cited Executive Decision Report.
7. The user reviews the report; no external action is taken by the platform.

## 6. Functional requirements

### 6.1 Unified knowledge base

- Ingest approved public documents and structured datasets while preserving raw copies and source metadata.
- Clean, normalize, chunk, embed, and index documents without losing provenance.
- Store relational/structured records in PostgreSQL and semantic indexes in Qdrant.
- Support role-specific retrieval filters over the same corpus, including source type, date, geography, category, provenance class, and access scope.

### 6.2 Agent orchestration

- CEO Planning Agent: planning, delegation, state tracking, and result collection.
- Market Intelligence Agent: market, industry, demand, regional/category trends, opportunities/threats, feasibility.
- Customer Behavior Agent: public reviews/ratings/sentiment, concerns, evidence-based price sensitivity, segment impact.
- Competitor Intelligence Agent: public competitors, products, prices, positioning, potential responses, and risks.
- Finance Analysis Agent: revenue, costs, expenses, profitability, sales, and deterministic financial scenario analysis.
- Recommendation Agent: cross-agent comparison, strategies/alternatives, final recommendation, sources, assumptions, limitations, risks, and confidence.

### 6.3 Controlled simulation

- Support initial scenario types: price change, marketing budget change, and market/category expansion.
- Record baseline, proposed inputs, business rules, provenance, assumptions, version, and time horizon.
- Run against an isolated snapshot; source records remain immutable.
- Use deterministic numerical logic for calculated outcomes and agents only for qualitative interpretation.
- Return comparable strategy alternatives with uncertainty and limitations.

### 6.4 Executive Decision Report

The final report must contain:

1. Executive Summary
2. Scenario Details
3. Market Analysis
4. Customer Impact
5. Competitor Analysis
6. Financial Impact
7. Cross-Agent Analysis
8. Strategy Comparison / Simulation Results
9. Final Recommendation
10. Alternative Strategies
11. Risk Assessment
12. Evidence and Sources
13. Assumptions
14. Limitations

Every factual conclusion must link to source/evidence identifiers, and every non-factual value must display its provenance class.

## 7. Technology constraints

| Layer | Required direction |
| --- | --- |
| Web app | Next.js, React, TypeScript, Tailwind CSS, Shadcn/UI, Recharts or Apache ECharts |
| API/services | Python, FastAPI |
| Structured data | PostgreSQL |
| Cache/queues (as needed) | Redis |
| AI orchestration | LangGraph, LangChain, configurable LLM provider |
| Semantic retrieval | Qdrant |
| Computation | Deterministic Python/backend calculations |

## 8. Data and evidence contract

Each record and output must be classified as `REAL_PUBLIC_DATA`, `DERIVED_DATA`, `SYNTHETIC_DATA`, or `SIMULATION_ASSUMPTION`. Real public data requires source/date lineage. Derived data requires its source inputs and calculation version. Synthetic data is confined to development/testing/demo. Assumptions must be explicit and are never facts.

The Walmart M5 dataset is a historical Walmart dataset only. It is not current Walmart internal sales data.

## 9. Explainability and confidence

The Recommendation Agent must expose concise decision factors, evidence references, assumptions, conflicts, limitations, and a confidence score. The score must use a documented methodology based on source quality, relevance, recency, retrieval support, agent agreement, coverage, and material unresolved limitations. It must not claim statistical certainty unless separately validated.

## 10. Security requirements

Authentication, RBAC, secure password hashing, session/JWT security, TLS, secret management, upload validation/limits, safe document processing, audit logs, tenant isolation, prompt-injection defenses, output validation, secure CORS/security headers, rate limiting, and simulation sandboxing are required design constraints. See [SECURITY.md](SECURITY.md).
