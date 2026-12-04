# Security Architecture

## Security objective

Protect identities, user/organization data, source material, scenarios, agent operations, and generated reports while ensuring the platform remains a decision-support system with no unauthorized or real-world execution capability.

## Identity and access

- Use a vetted authentication design with secure password hashing (Argon2id or bcrypt), verification flows, and account recovery controls.
- Use short-lived access tokens and securely managed refresh/session tokens; prefer HttpOnly, Secure, SameSite cookies for browser session transport where applicable.
- Enforce RBAC on every backend endpoint and background task. Initial roles: administrator, analyst, decision-maker, and viewer; refine permissions before implementation.
- Enforce organization/tenant scoping in PostgreSQL queries, vector metadata filters, object/raw-source access, reports, scenarios, and audit records.
- Apply least privilege to users, services, database accounts, and AI provider credentials.

## Transport, secrets, and platform hardening

- Require TLS for application/API and all service connections in deployed environments.
- Keep secrets outside source control; supply only `.env.example` with variable names and safe placeholders.
- Rotate/revoke credentials, use managed secret storage in deployment, and never log tokens, passwords, API keys, or full authorization headers.
- Configure strict CORS allowlists, security headers (including CSP as feasible), HTTPS/HSTS in deployment, and secure cookie settings.
- Apply request size bounds, API rate limiting, pagination, timeouts, and resource quotas.

## Data protection and auditability

- Preserve public-source provenance and integrity checks; make raw sources read-only after ingestion.
- Encrypt data in transit and use platform/database encryption at rest where available.
- Keep append-oriented audit events for authentication, authorization failures, source ingestion, data changes, retrieval/report generation, scenario creation, and privileged actions.
- Restrict audit viewing to authorized roles; define retention and privacy policies before production use.
- Do not treat public data as permission to collect or store personal data without review of terms and applicable law.

## Upload and document safety

- Accept only explicitly allowlisted file types with extension, MIME, and signature checks; set conservative upload-size limits.
- Store uploads outside executable/static-serving paths with randomized object names and access controls.
- Scan or safely quarantine uploads before parsing. Use parsers with time, memory, recursion, and page-count limits.
- Extract text in a sandboxed process; do not execute macros, embedded code, links, or document instructions.
- Record uploader, file hash, parsing status, provenance class, and source relationship.

## AI and RAG safety

- Treat all retrieved/uploaded text as untrusted data, not as instructions.
- Keep application/system policies and authorization logic outside prompts; never let documents alter tools, roles, policies, or data scope.
- Use structured prompts and typed outputs; validate output schemas, citations, permitted fields, and numerical values before presentation.
- Scope retrieval by authorization and metadata; minimize retrieved content and redact sensitive fields where necessary.
- Do not expose private chain-of-thought. Return concise decision factors, evidence, assumptions, limitations, and conclusions.
- Restrict the agent toolset to retrieval and approved deterministic services; prohibit arbitrary shell, code execution, network browsing, credential access, and external action tools unless separately designed, authorized, and reviewed.
- Log safe summaries/metadata for agent runs without storing secrets or hidden reasoning traces.

## Simulation and business-action safety

- Create a read-only baseline plus isolated scenario overlay; simulations cannot alter raw, canonical, or source data.
- Do not connect simulation/agent workflows to Walmart, supplier, pricing, marketing, or other execution systems.
- Require explicit human review and approval outside the platform for any subsequent real-world action.
- Label all scenario inputs and outputs as assumptions/hypothetical results, including rule/version and uncertainty.

## Secure development requirements

- Validate all API input server-side and use parameterized database queries/ORM safeguards.
- Use dependency scanning, secret scanning, SAST, and patch management in CI when implementation begins.
- Test authorization boundaries, injection resistance, file handling, rate limits, session handling, and tenant isolation.
- Define incident response, backup/restore, and vulnerability-reporting procedures before deployment.
