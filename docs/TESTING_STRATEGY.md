# Testing Strategy

## Test principles

- Test evidence, provenance, authorization, deterministic reproducibility, and safety—not only successful UI/API responses.
- Use labelled fixtures. Synthetic fixtures must be explicitly marked `SYNTHETIC_DATA` and may not be presented as Walmart facts.
- Keep tests isolated from external business systems and from unapproved public-data downloads.
- Automate regression tests in CI once the implementation exists.

## Unit tests

- API request/response schemas, validation, authorization helpers, provenance rules, and report-section validation.
- Parsers, cleaners, chunking logic, metadata construction, and source-date handling.
- Deterministic finance formulas, rounding, units/currency, boundary cases, and calculation-version tracking.
- Simulation business rules for price, marketing budget, and market/category expansion; verify source baseline immutability.
- Confidence-score component calculations and disclosure logic.

## Integration tests

- FastAPI with PostgreSQL migrations/repositories and tenant-scoped queries.
- Ingestion from a controlled fixture through raw capture, canonical storage, Qdrant metadata, and retrieval.
- Redis-dependent workflows when introduced, including expiry and rate-limit behaviour.
- Authentication/session/JWT flows, RBAC enforcement, audit-event production, and error handling.
- Frontend-to-API scenario/report flows after the frontend is implemented.

## RAG tests

- Curate a small question set with approved expected source passages/records and provenance classes.
- Measure retrieval relevance (for example Recall@k and citation support), metadata-filter correctness, source recency handling, and no-cross-tenant retrieval.
- Test conflicting, stale, irrelevant, adversarial, and prompt-injection-bearing documents.
- Verify every final factual statement is either cited or marked unavailable/limited; verify M5 wording is historical and never "current internal".
- Monitor embedding/chunking/index version changes with regression fixtures.

## Agent tests

- Validate CEO planning selection/decomposition and specialist state transitions with mocked LLM outputs.
- Validate each agent's typed output: status, evidence IDs, assumptions, limitations, confidence inputs, and no unsupported claims.
- Test incomplete specialist results, conflicting evidence, timeouts, retries, and graceful report limitations.
- Confirm Finance Analysis Agent calls deterministic calculation services and does not produce unverified arithmetic.
- Confirm Recommendation Agent includes the required report sections, alternatives, conflicts, and concise rationale without chain-of-thought.

## Simulation tests

- Snapshot a baseline, execute a scenario, and verify raw/canonical datasets have identical hashes/row counts before and after.
- Test deterministic repeatability for identical inputs and versioned differences when business rules change.
- Validate input bounds, units, time horizons, constraints, assumption labels, and scenario authorization.
- Compare alternatives and assert labels distinguish public evidence, derived results, synthetic fixtures, and assumptions.
- Test rejection of attempts to call real execution systems or mutate source data.

## Security tests

- RBAC matrix and tenant-isolation tests for API, reports, sources, vectors, scenarios, and audit logs.
- Password hashing, login throttling, token expiry/rotation/revocation, cookie settings, CORS, headers, and rate-limit tests.
- Input validation plus injection tests for SQL, path traversal, XSS, SSRF, malicious file metadata, and unsafe document parsing.
- Prompt-injection tests that attempt to override policy, exfiltrate data, change tools, or reveal chain-of-thought.
- Dependency/secret/SAST scans and remediation tracking once project dependencies are introduced.

## Acceptance and release checks

Before a milestone is accepted, verify: all required tests pass; provenance labels appear in reports; all report sections render; citations resolve to authorized sources; calculations are reproducible; simulation does not mutate source data; no secrets are committed; and known limitations are visible. Record evaluation results and unresolved risks in project documentation.
