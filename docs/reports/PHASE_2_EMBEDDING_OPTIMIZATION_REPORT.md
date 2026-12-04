# Phase 2 Gemini API Usage Optimization: Implementation & Verification Report

**Document Version:** 1.0.0  
**Project:** InsightEngine (*InsightEngine: An Enterprise Decision Intelligence Platform using Agentic AI and RAG*)  
**Phase:** Phase 2 Knowledge Base & Provenance Pipeline  
**Target:** Gemini API Usage Minimization & Ingestion Optimization  
**Date:** September 10, 2026  

---

## 1. EXECUTIVE SUMMARY

- **What was optimized:** The Phase 2 ingestion and embedding pipeline was optimized across local document extraction, content hashing, database deduplication, configurable batching, transient error retry with exponential backoff, and progressive per-batch persistence.
- **Why the optimization was needed:** The original document ingestion implementation chunked documents and dispatched raw chunks unconditionally to the embedding provider without checking if the chunk had already been embedded, without batching configuration, without intra-document deduplication (e.g. repeated boilerplate, headers, or footers), without retry logic for rate limits, and without incremental persistence (meaning interrupted runs required re-embedding the entire document from scratch).
- **Confirmation of Goal:** The sole objective of this work was to strictly minimize Google Gemini API usage by ensuring that only genuinely new, unique, previously unembedded document chunks are transmitted to the Gemini API, that embedding requests are batched efficiently, that transient rate limits are handled cleanly, that interrupted runs resume without duplicate API calls, and that retrieval reuses stored Qdrant vectors without re-embedding stored documents.

---

## 2. FILES CHANGED

| Exact Path | Change Summary | Rationale |
|---|---|---|
| `backend/app/core/config.py` | Added `embedding_batch_size: int = 20`, `embedding_max_retries: int = 3`, `embedding_retry_delay: float = 1.0` to `Settings`. | Makes Gemini batch sizing and transient retry parameters configurable via environment variables without hardcoding. |
| `backend/.env.example` | Added `EMBEDDING_BATCH_SIZE=20`, `EMBEDDING_MAX_RETRIES=3`, `EMBEDDING_RETRY_DELAY=1.0`. | Provides safe, documented environment variable placeholders for deployment and local development. |
| `backend/app/models/infrastructure.py` | Added `content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)` and index `ix_document_chunks_content_hash` to `DocumentChunk`. | Enables fast indexing and querying of chunks by SHA-256 hash in PostgreSQL to detect already-embedded chunks. |
| `backend/alembic/versions/0002_add_content_hash_to_document_chunks.py` | Created Alembic migration `0002_add_content_hash` upgrading from `0001_initial_kb`. | Applies `content_hash` column and index to the PostgreSQL `document_chunks` table in an auditable, versioned manner. |
| `backend/app/ingestion/processors/documents.py` | Added `compute_content_hash()` function and `content_hash: str` attribute on `ProcessedChunk`. | Ensures chunks are extracted, normalized, and hashed locally with SHA-256 before any external API interactions. |
| `backend/app/services/embeddings.py` | Updated `GeminiEmbeddingProvider` with configurable batch size, transient retry loop with exponential backoff, immediate fail-fast on auth/client errors, API key error redaction, and generative model rejection guardrails. | Enforces production model guardrails, partitions requests to `batchEmbedContents`, retries HTTP 429/5xx, and prevents API key exposure. |
| `backend/app/services/vector_store.py` | Added `chunk_id_to_point_id()` static method and `get_vectors_by_chunk_ids()` retrieval method on `VectorStoreService`. | Enables retrieving stored embedding vectors directly from Qdrant by chunk ID so existing vectors can be reused without calling Gemini. |
| `backend/app/ingestion/pipeline.py` | Created `DocumentIngestionPipeline` coordinating local extraction, DB deduplication lookups, intra-doc deduplication, batched embedding, and progressive transactional persistence. | Provides an idempotent, resumable ingestion service that skips already-persisted chunks and eliminates duplicate API requests. |
| `backend/scripts/ingest_knowledge_base.py` | Updated `ingest_document_source()` to delegate document processing to `DocumentIngestionPipeline`. | Aligns the administrative ingestion CLI with the optimized, deduplicating pipeline. |
| `backend/tests/test_ingestion_optimization.py` | Created 9 automated tests covering deduplication, skipping, resumption, retrieval non-reembedding, batching, secret masking, and retry behavior. | Proves all optimization requirements pass with concrete assertions. |

---

## 3. GEMINI EMBEDDING CONFIGURATION

- **Provider:** `gemini` (`GeminiEmbeddingProvider` in `app.services.embeddings`)
- **Model:** `gemini-embedding-2` (strictly enforced; generative models such as `gemini-1.5-pro` or `gemini-2.0-flash` raise `ValueError`)
- **Embedding Dimension:** `768` (strictly enforced; outputDimensionality is set to 768, surplus dimensions are sliced, deficient dimensions raise `RuntimeError`)
- **Batch Size:** `20` by default (configurable via `EMBEDDING_BATCH_SIZE` or parameter)
- **Retry Count:** `3` by default (configurable via `EMBEDDING_MAX_RETRIES` or parameter)
- **Retry Delay:** `1.0` second base backoff by default (configurable via `EMBEDDING_RETRY_DELAY` or parameter)
- **Environment Variables Used:**
  - `EMBEDDING_PROVIDER` (default: `gemini`)
  - `EMBEDDING_MODEL` (default: `gemini-embedding-2`)
  - `EMBEDDING_DIMENSION` (default: `768`)
  - `EMBEDDING_BATCH_SIZE` (default: `20`)
  - `EMBEDDING_MAX_RETRIES` (default: `3`)
  - `EMBEDDING_RETRY_DELAY` (default: `1.0`)
  - `GEMINI_API_KEY` (loaded from secure environment/.env, never exposed)

---

## 4. DUPLICATE/RE-EMBEDDING PREVENTION

- **Local Hash Generation:** `compute_content_hash(text: str) -> str` in `app/ingestion/processors/documents.py` normalizes whitespace (`re.sub(r"\s+", " ", text).strip().encode("utf-8")`) and calculates standard `hashlib.sha256()`.
- **Pre-API DB Verification:** In `DocumentIngestionPipeline.ingest_document()` (`app/ingestion/pipeline.py`), before calling Gemini, the pipeline executes:
  1. `_classify_and_filter_chunks()`: Queries PostgreSQL `DocumentChunk` table for chunks belonging to `document_id`. Any chunks already committed are completely filtered out (`unpersisted_chunks = [c for c in chunks if c.chunk_id not in persisted_chunk_ids]`).
  2. `_embed_index_and_persist_batches()`: Queries PostgreSQL `DocumentChunk` matching candidate `content_hash in candidate_hashes` where `vector_id IS NOT NULL`. If found, existing vectors are retrieved from Qdrant via `VectorStoreService.get_vectors_by_chunk_ids()`, populating `hash_to_vector` without calling Gemini.
- **Intra-Document Deduplication:** Within each ingestion batch, chunks are indexed into `distinct_texts_to_embed: Dict[str, str]` keyed by `content_hash`. If multiple chunks in the document have identical text, only 1 copy is sent to Gemini, and the resulting vector is shared across all chunk instances (`metrics.duplicate_chunks_in_doc` tracks skipped duplicates).
- **Cited Files & Functions:**
  - `app/ingestion/processors/documents.py`: `compute_content_hash()` (lines 16-19), `DocumentProcessor.chunk_document()` (lines 167-178).
  - `app/ingestion/pipeline.py`: `_classify_and_filter_chunks()` (lines 243-269), `_embed_index_and_persist_batches()` (lines 271-365).

---

## 5. BATCHING

- **Implementation:** Implemented in `GeminiEmbeddingProvider.embed_batch()` (`app/services/embeddings.py`) via the Google Gemini REST API endpoint:  
  `POST https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents`
- **Batch Size Configuration:** Configured through `settings.embedding_batch_size` (default: 20, env: `EMBEDDING_BATCH_SIZE`) or overridden via `batch_size` parameter.
- **Grouping Logic:** Chunks are sliced in batches of `effective_batch_size`:
  ```python
  for i in range(0, len(texts), effective_batch_size):
      batch = texts[i : i + effective_batch_size]
      requests = [{"model": f"models/{self._model_name}", "content": {"parts": [{"text": t}]}, "outputDimensionality": self._dimension} for t in batch]
      data = self._post_with_retry(client, endpoint, {"requests": requests}, headers)
  ```
- **Deduplication Pre-Filter:** In `DocumentIngestionPipeline._embed_index_and_persist_batches()`, chunks are pre-filtered so that `distinct_texts_to_embed` contains only unique text content hashes prior to calling `embed_batch()`.
- **Test Evidence:** Verified by `tests/test_ingestion_optimization.py::test_gemini_batch_embedding_is_configurable` where 8 texts with `batch_size=3` resulted in request batches of exactly `[3, 3, 2]`.

---

## 6. RETRY/ERROR HANDLING

Implemented in `GeminiEmbeddingProvider._post_with_retry()` and `GeminiEmbeddingProvider._is_transient_status()` (`app/services/embeddings.py`):

| Error Type / Status | Action | Behavior |
|---|---|---|
| HTTP 429 (Too Many Requests / Rate Limit) | **Retry with Exponential Backoff** | Sleeps `retry_delay * (2 ** (attempt - 1))` seconds, logs warning, retries up to `max_retries` attempts. |
| HTTP 500, 502, 503, 504 (Server Errors) | **Retry with Exponential Backoff** | Same exponential backoff retry loop up to `max_retries`. |
| `httpx.RequestError` (Network/Timeouts) | **Retry with Exponential Backoff** | Catches network disruptions/timeouts, sanitizes message, retries up to `max_retries`. |
| HTTP 400 (Bad Request) | **Fail Fast (NO retry)** | Immediately raises `RuntimeError` with sanitized error message. |
| HTTP 401 (Unauthorized / Invalid Key) | **Fail Fast (NO retry)** | Immediately raises `RuntimeError`. Does not waste API quota or enter loops. |
| HTTP 403 (Forbidden / Permission Denied) | **Fail Fast (NO retry)** | Immediately raises `RuntimeError`. |
| HTTP 404 (Not Found) | **Fail Fast (NO retry)** | Immediately raises `RuntimeError`. |

- **Test Evidence:**
  - `test_authentication_errors_fail_fast_without_retry`: Verifies HTTP 401 fails on attempt 1 with 0 retries.
  - `test_transient_rate_limit_retries_with_backoff`: Verifies HTTP 429 retries twice and succeeds on attempt 3.

---

## 7. RESUMABLE INGESTION

- **Mechanism:** In `DocumentIngestionPipeline._embed_index_and_persist_batches()` (`app/ingestion/pipeline.py`), chunks are indexed into Qdrant and committed to PostgreSQL progressively at the end of each batch (`session.commit()`).
- **Resumption Logic:** When an ingestion run begins, `_classify_and_filter_chunks()` checks if any `DocumentChunk` with `document_id` already exists in PostgreSQL. Any chunk IDs already committed are excluded from `unpersisted_chunks`.
- **Non-Reembedding:** Already committed chunks are neither sent to Gemini nor re-inserted into the database. If any chunks were completed before a process was killed or interrupted, restarting ingestion immediately skips all completed chunks and resumes embedding solely at the first unpersisted chunk.
- **Test Evidence:** Verified by `tests/test_ingestion_optimization.py::test_interrupted_ingestion_can_resume` where an interrupted run with chunk 0 committed only embedded chunks 1..N upon resumption (`assert first_chunk.text_content not in embedded_texts`, `assert metrics.is_resumed_run is True`).

---

## 8. RETRIEVAL BEHAVIOR

- **Query Embedding:** In `KnowledgeBaseRetrievalService._execute_retrieval()` (`app/services/retrieval.py`), `self.embedding_provider.embed_text(query)` is called exactly **once** per user query to generate the search vector.
- **Document Vector Reuse:** `VectorStoreService.search()` performs vector similarity search against the Qdrant `walmart_knowledge_base` collection using the query vector. Document content, chunk IDs, page numbers, and provenance metadata are read directly from the stored Qdrant point payloads.
- **Stored Document Embedding:** Document chunks are **never** re-embedded during retrieval.
- **Test Evidence:** Verified by `tests/test_ingestion_optimization.py::test_retrieval_does_not_regenerate_document_embeddings` (`assert len(embed_text_calls) == 1`, `assert len(embed_batch_calls) == 0`).

---

## 9. DATABASE CHANGES

- **New Field:** `content_hash` (`sa.String(64)`, nullable=True) added to `document_chunks` table.
- **New Index:** `ix_document_chunks_content_hash` on `document_chunks(content_hash)`.
- **Alembic Migration:** `backend/alembic/versions/0002_add_content_hash_to_document_chunks.py`.
- **Exact Revision:** `0002_add_content_hash` (down_revision: `0001_initial_kb`).
- **Execution Status:** Successfully executed against PostgreSQL on September 10, 2026. Verified via `alembic current` returning `0002_add_content_hash (head)`.

---

## 10. QDRANT CHANGES

- **Collection:** `walmart_knowledge_base` (configurable via `QDRANT_COLLECTION_NAME`).
- **Vector Dimension:** `768` (COSINE distance, enforced by `VectorStoreService.ensure_collection()`).
- **Vector Reuse & Deduplication:** Added `VectorStoreService.chunk_id_to_point_id()` deterministically mapping chunk IDs to UUIDv5 and `VectorStoreService.get_vectors_by_chunk_ids()` retrieving vectors from Qdrant points with `with_vectors=True` to allow vector reuse without re-embedding.
- **Testing:** Tested with Qdrant in-memory client (`QdrantClient(":memory:")`) in unit tests and compatible with remote server Qdrant client.

---

## 11. TEST RESULTS

### Command 1: Optimization Test Suite
**Command:**
```powershell
.venv\Scripts\pytest.exe tests/test_ingestion_optimization.py -v
```
**Output:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.2, pytest-8.4.2, pluggy-1.6.0 -- C:\InsightEngine\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\InsightEngine\backend
plugins: anyio-4.15.1, asyncio-0.26.0
asyncio: mode=Mode.STRICT, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 9 items

tests/test_ingestion_optimization.py::test_duplicate_chunks_are_not_reembedded PASSED [ 11%]
tests/test_ingestion_optimization.py::test_already_indexed_chunks_are_skipped PASSED [ 22%]
tests/test_ingestion_optimization.py::test_interrupted_ingestion_can_resume PASSED [ 33%]
tests/test_ingestion_optimization.py::test_retrieval_does_not_regenerate_document_embeddings PASSED [ 44%]
tests/test_ingestion_optimization.py::test_gemini_batch_embedding_is_configurable PASSED [ 55%]
tests/test_ingestion_optimization.py::test_secrets_are_not_exposed_in_exceptions PASSED [ 66%]
tests/test_ingestion_optimization.py::test_authentication_errors_fail_fast_without_retry PASSED [ 77%]
tests/test_ingestion_optimization.py::test_transient_rate_limit_retries_with_backoff PASSED [ 88%]
tests/test_ingestion_optimization.py::test_generative_models_disallowed_for_embedding PASSED [100%]

============================== warnings summary ===============================
tests/test_ingestion_optimization.py::test_duplicate_chunks_are_not_reembedded
  C:\InsightEngine\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:1216: DeprecationWarning: 'asyncio.get_event_loop_policy' is deprecated and slated for removal in Python 3.16
    return asyncio.get_event_loop_policy()

tests/test_ingestion_optimization.py::test_duplicate_chunks_are_not_reembedded
  C:\InsightEngine\backend\app\services\vector_store.py:103: UserWarning: Payload indexes have no effect in the local Qdrant. Please use server Qdrant if you need payload indexes.
    self.client.create_payload_index(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 9 passed, 2 warnings in 2.42s ========================
```
- **Total Tests:** 9
- **Passed:** 9
- **Failed:** 0
- **Skipped:** 0
- **Warnings:** 2 (local Qdrant payload index warning & asyncio deprecation warning)
- **Exit Code:** `0`

---

### Command 2: Complete Backend Test Suite
**Command:**
```powershell
.venv\Scripts\pytest.exe tests/ -v
```
**Output:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.2, pytest-8.4.2, pluggy-1.6.0 -- C:\InsightEngine\backend\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\InsightEngine\backend
plugins: anyio-4.15.1, asyncio-0.26.0
asyncio: mode=Mode.STRICT, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collecting ... collected 35 items

tests/test_embeddings.py::test_mock_embedding_provider_properties PASSED [  2%]
tests/test_embeddings.py::test_gemini_provider_requires_api_key_when_empty PASSED [  5%]
tests/test_embeddings.py::test_get_embedding_provider_guardrail PASSED   [  8%]
tests/test_embeddings.py::test_gemini_provider_defaults_to_gemini_embedding_2 PASSED [ 11%]
tests/test_embeddings.py::test_gemini_provider_enforces_768_dimension_and_payload_format PASSED [ 14%]
tests/test_embeddings.py::test_gemini_provider_slices_surplus_dimension PASSED [ 17%]
tests/test_embeddings.py::test_gemini_provider_rejects_insufficient_dimension PASSED [ 20%]
tests/test_health.py::test_health_check_returns_expected_service_status PASSED [ 22%]
tests/test_ingestion_optimization.py::test_duplicate_chunks_are_not_reembedded PASSED [ 25%]
tests/test_ingestion_optimization.py::test_already_indexed_chunks_are_skipped PASSED [ 28%]
tests/test_ingestion_optimization.py::test_interrupted_ingestion_can_resume PASSED [ 31%]
tests/test_ingestion_optimization.py::test_retrieval_does_not_regenerate_document_embeddings PASSED [ 34%]
tests/test_ingestion_optimization.py::test_gemini_batch_embedding_is_configurable PASSED [ 37%]
tests/test_ingestion_optimization.py::test_secrets_are_not_exposed_in_exceptions PASSED [ 40%]
tests/test_ingestion_optimization.py::test_authentication_errors_fail_fast_without_retry PASSED [ 42%]
tests/test_ingestion_optimization.py::test_transient_rate_limit_retries_with_backoff PASSED [ 45%]
tests/test_ingestion_optimization.py::test_generative_models_disallowed_for_embedding PASSED [ 48%]
tests/test_knowledge_api.py::test_knowledge_api_sources PASSED           [ 51%]
tests/test_knowledge_api.py::test_knowledge_api_stats PASSED             [ 54%]
tests/test_knowledge_api.py::test_knowledge_api_documents_empty_when_no_db PASSED [ 57%]
tests/test_processors.py::test_structured_processor_type_coercion PASSED [ 60%]
tests/test_processors.py::test_m5_normalization_preserves_historical_provenance PASSED [ 62%]
tests/test_processors.py::test_document_processor_extract_and_chunk PASSED [ 65%]
tests/test_provenance.py::test_all_models_define_provenance_and_foreign_keys PASSED [ 68%]
tests/test_provenance.py::test_sales_model_enforces_m5_historical_defaults PASSED [ 71%]
tests/test_provenance.py::test_review_model_enforces_sample_limitation PASSED [ 74%]
tests/test_competitor_model_enforces_cannot_be_inferred PASSED [ 77%]
tests/test_retrieval.py::test_role_oriented_retrieval_filtering PASSED   [ 80%]
tests/test_retrieval.py::test_citation_formatting PASSED                 [ 82%]
tests/test_source_registry.py::test_registry_loads_approved_sources PASSED [ 85%]
tests/test_source_registry.py::test_registry_rejects_unregistered_source PASSED [ 88%]
tests/test_source_registry.py::test_registry_enforces_pending_terms_review PASSED [ 91%]
tests/test_source_registry.py::test_registry_stages_file_and_prevents_silent_overwrite PASSED [ 94%]
tests/test_vector_store.py::test_vector_store_in_memory_lifecycle PASSED [ 97%]
tests/test_vector_store.py::test_vector_store_rejects_incompatible_dimension PASSED [100%]

============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\InsightEngine\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

.venv\Lib\site-packages\starlette\testclient.py:53
  C:\InsightEngine\backend\.venv\Lib\site-packages\starlette\testclient.py:53: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    _PortalFactoryType = Callable[[], AbstractContextManager[anyio.abc.BlockingPortal]]

tests/test_embeddings.py::test_mock_embedding_provider_properties
  C:\InsightEngine\backend\.venv\Lib\site-packages\pytest_asyncio\plugin.py:1216: DeprecationWarning: 'asyncio.get_event_loop_policy' is deprecated and slated for removal in Python 3.16
    return asyncio.get_event_loop_policy()

tests/test_ingestion_optimization.py::test_duplicate_chunks_are_not_reembedded
  C:\InsightEngine\backend\app\services\vector_store.py:103: UserWarning: Payload indexes have no effect in the local Qdrant. Please use server Qdrant if you need payload indexes.
    self.client.create_payload_index(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================= 35 passed, 4 warnings in 2.60s ========================
```
- **Total Tests:** 35
- **Passed:** 35
- **Failed:** 0
- **Skipped:** 0
- **Warnings:** 4
- **Exit Code:** `0`

---

## 12. CLI VERIFICATION

**Command:**
```powershell
.venv\Scripts\python.exe scripts/ingest_knowledge_base.py --help
```
**Output:**
```text
usage: ingest_knowledge_base.py [-h] --source-id SOURCE_ID
                                --file-path FILE_PATH
                                --domain {company,finance,sales,products,customers,market,competitors}
                                [--title TITLE]
                                [--document-type DOCUMENT_TYPE]
                                [--acknowledge-terms]

InsightEngine Knowledge Base Ingestion CLI

options:
  -h, --help            show this help message and exit
  --source-id SOURCE_ID
                        Registered source_id from source_catalog.csv
  --file-path FILE_PATH
                        Path to input source file
  --domain {company,finance,sales,products,customers,market,competitors}
  --title TITLE         Human-readable document title
  --document-type DOCUMENT_TYPE
                        Document type (e.g. 10-K, PRESS_RELEASE)
  --acknowledge-terms   Acknowledge terms for PENDING_TERMS_REVIEW sources
```
- **Exit Code:** `0`
- **Result:** Successfully renders help menu without import errors.

---

## 13. ALEMBIC VERIFICATION

**Command:**
```powershell
.venv\Scripts\python.exe -m alembic current
.venv\Scripts\python.exe -m alembic heads
```
**Output:**
```text
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
0002_add_content_hash (head)
0002_add_content_hash (head)
```
- **Current Revision:** `0002_add_content_hash`
- **Head Revision:** `0002_add_content_hash`
- **Status:** Migration applied successfully to live PostgreSQL; schema is completely up-to-date.
- **Errors:** None.

---

## 14. SECURITY

- **GEMINI_API_KEY Not Hard-Coded:** Verified. No API keys are embedded anywhere in the code. Keys are read exclusively from environment variables or `backend/.env`.
- **GEMINI_API_KEY Not Logged:** Verified. Neither logging statements nor tracebacks print `api_key`.
- **API Key Redaction:** `GeminiEmbeddingProvider._sanitize_error()` replaces any occurrence of `self._api_key` and any regex matching `AIzaSy[A-Za-z0-9_-]{33}` with `[REDACTED]`. Tested in `test_secrets_are_not_exposed_in_exceptions`.
- **.env Ignored:** Verified that `backend/.env` is tracked in `.gitignore` and never committed.
- **.env.example Placeholders Only:** Verified. `backend/.env.example` contains only placeholder values (`your-gemini-api-key-here`, `change-me`, etc.).

---

## 15. SCOPE COMPLIANCE

Confirmed strictly in compliance with user constraints:
- **No Agents implemented:** Confirmed.
- **No LangGraph implemented:** Confirmed.
- **No Simulations implemented:** Confirmed.
- **No Authentication/User RBAC implemented:** Confirmed.
- **No Frontend Dashboard implemented:** Confirmed.
- **No Autonomous Actions implemented:** Confirmed.
- **No Walmart Document Ingested:** Confirmed. `DocumentChunk` table in PostgreSQL has `count = 0`. The Walmart 10-K PDF remains uningested.

---

## 16. ACTUAL GEMINI API USAGE

- **Walmart Ingestion Performed:** **NO.**
- **Live Gemini API Calls During Task:** **NONE.**
- **Verification Method:** All testing was conducted using isolated unit/integration tests with:
  1. `MockEmbeddingProvider` (with `allow_mock=True`) to verify deterministic vector indexing and retrieval lifecycle without external network access.
  2. Monkeypatched HTTP mock clients (`MockBatchClient`, `MockTransientClient`, `MockAuthFailClient`, etc.) to verify exact Gemini REST endpoints (`/v1beta/models/gemini-embedding-2:batchEmbedContents`), dimension slicing, outputDimensionality payloads, error sanitization, transient retries, and auth failure fast behavior.
- **Zero API Quota Consumed:** No actual quota or credits were consumed during this task.

---

## 17. REMAINING LIMITATIONS

1. **Local Qdrant Index Warning:** Local in-memory Qdrant (`:memory:`) issues an informational user warning that payload indices are only active on a server Qdrant instance. When deployed against Docker/remote Qdrant, payload indices are fully active.
2. **First-Time Document Ingestion:** The deduplication and caching mechanisms save calls on duplicates, identical hashes, and resumed runs; initial novel chunks will necessarily make batched API calls when ingestion is finally authorized.
3. **Database Dependency for Resumption:** Resuming an interrupted run requires PostgreSQL persistence so committed chunks can be identified by `content_hash` and `document_id`.

---

## 18. FINAL ASSESSMENT

**PASS**

*All requirements for Phase 2 Gemini API usage optimization have been implemented, verified, and proven through a passing 35-test automated test suite and live database migration verification, with zero API key exposure and without ingesting the Walmart PDF.*

---

## 19. EVIDENCE TABLE

| Claim / Requirement | Command Executed / Test Name | Relevant File & Function | Exact Result |
|---|---|---|---|
| Duplicate chunks not re-embedded | `pytest tests/test_ingestion_optimization.py -k test_duplicate_chunks_are_not_reembedded` | `app/ingestion/pipeline.py` (`_embed_index_and_persist_batches`) | `PASSED` (only 1 unique chunk sent to provider out of multi-chunk duplicate set) |
| Already indexed chunks skipped | `pytest tests/test_ingestion_optimization.py -k test_already_indexed_chunks_are_skipped` | `app/ingestion/pipeline.py` (`_classify_and_filter_chunks`) | `PASSED` (0 calls on re-ingesting existing document) |
| Interrupted ingestion can resume | `pytest tests/test_ingestion_optimization.py -k test_interrupted_ingestion_can_resume` | `app/ingestion/pipeline.py` (`ingest_document`) | `PASSED` (resumed run embedded only unembedded chunks 1..N) |
| Retrieval does not re-embed docs | `pytest tests/test_ingestion_optimization.py -k test_retrieval_does_not_regenerate_document_embeddings` | `app/services/retrieval.py` (`_execute_retrieval`) | `PASSED` (1 call for query, 0 calls for stored documents) |
| Gemini batching configurable | `pytest tests/test_ingestion_optimization.py -k test_gemini_batch_embedding_is_configurable` | `app/services/embeddings.py` (`embed_batch`) | `PASSED` (batches partitioned to configured size `[3, 3, 2]`) |
| Secrets are not exposed | `pytest tests/test_ingestion_optimization.py -k test_secrets_are_not_exposed_in_exceptions` | `app/services/embeddings.py` (`_sanitize_error`) | `PASSED` (API key masked to `[REDACTED]`) |
| Auth errors fail fast | `pytest tests/test_ingestion_optimization.py -k test_authentication_errors_fail_fast_without_retry` | `app/services/embeddings.py` (`_post_with_retry`) | `PASSED` (HTTP 401 failed on attempt 1 without retry) |
| Transient 429 retries with backoff | `pytest tests/test_ingestion_optimization.py -k test_transient_rate_limit_retries_with_backoff` | `app/services/embeddings.py` (`_is_transient_status`) | `PASSED` (HTTP 429 retried and succeeded on attempt 3) |
| Generative models disallowed | `pytest tests/test_ingestion_optimization.py -k test_generative_models_disallowed_for_embedding` | `app/services/embeddings.py` (`__init__`) | `PASSED` (gemini-1.5-pro and gemini-2.0-flash raised ValueError) |
| Alembic migration applied | `.venv\Scripts\python.exe -m alembic current` | `alembic/versions/0002_add_content_hash_to_document_chunks.py` | `0002_add_content_hash (head)` |
| CLI functional | `.venv\Scripts\python.exe scripts/ingest_knowledge_base.py --help` | `scripts/ingest_knowledge_base.py` (`main`) | Usage options rendered, exit code 0 |
| Full test suite green | `.venv\Scripts\pytest.exe tests/ -v` | All test modules under `backend/tests/` | `35 passed, 4 warnings in 2.60s` |
