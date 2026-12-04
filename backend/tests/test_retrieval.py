from app.ingestion.processors.documents import ProcessedChunk
from app.services.embeddings import MockEmbeddingProvider
from app.services.retrieval import KnowledgeBaseRetrievalService, format_citation
from app.services.vector_store import SearchResult, VectorStoreService


def test_role_oriented_retrieval_filtering() -> None:
    provider = MockEmbeddingProvider(dimension=768)
    vector_store = VectorStoreService(
        collection_name="test_retrieval_kb",
        embedding_provider=provider,
        in_memory=True,
    )
    vector_store.ensure_collection(dimension=768)

    # Populate sample chunks across domains
    chunks = [
        ProcessedChunk(
            chunk_id="chk-ceo-01",
            document_id="doc-ceo",
            source_id="WMT-SEC-10K-FY2024",
            chunk_index=0,
            page_number=4,
            text_content="Walmart corporate strategy centers on everyday low prices and omnichannel convenience.",
            token_count=13,
            provenance_class="REAL_PUBLIC_DATA",
            domain="company",
        ),
        ProcessedChunk(
            chunk_id="chk-mkt-01",
            document_id="doc-mkt",
            source_id="US-CENSUS-MRTS",
            chunk_index=0,
            page_number=1,
            text_content="U.S. retail trade sales increased 3.2 percent year over year in the general merchandise category.",
            token_count=16,
            provenance_class="REAL_PUBLIC_DATA",
            domain="market",
        ),
        ProcessedChunk(
            chunk_id="chk-cust-01",
            document_id="doc-cust",
            source_id="WMT-REVIEWS-SAMPLE",
            chunk_index=0,
            page_number=None,
            text_content="Customer feedback highlights fast curbside pickup and affordable grocery selection.",
            token_count=11,
            provenance_class="REAL_PUBLIC_DATA",
            domain="customers",
        ),
        ProcessedChunk(
            chunk_id="chk-comp-01",
            document_id="doc-comp",
            source_id="WMT-SEC-10K-FY2024",
            chunk_index=0,
            page_number=12,
            text_content="Target reported competitive promotional pricing in home and apparel merchandise.",
            token_count=11,
            provenance_class="REAL_PUBLIC_DATA",
            domain="competitors",
        ),
        ProcessedChunk(
            chunk_id="chk-fin-01",
            document_id="doc-fin",
            source_id="WMT-SEC-10K-FY2024",
            chunk_index=0,
            page_number=45,
            text_content="Operating income grew 32.2% to $27.0 billion compared to $20.4 billion in fiscal 2023.",
            token_count=15,
            provenance_class="REAL_PUBLIC_DATA",
            domain="finance",
        ),
    ]

    embeddings = [provider.embed_text(c.text_content) for c in chunks]
    vector_store.index_chunks(chunks=chunks, embeddings=embeddings)

    retrieval_service = KnowledgeBaseRetrievalService(
        vector_store=vector_store,
        embedding_provider=provider,
    )

    # 1. Test CEO retrieval (domain="company")
    ceo_results = retrieval_service.retrieve_for_ceo("corporate operating model", limit=5)
    assert len(ceo_results) == 1
    assert ceo_results[0].domain == "company"
    assert ceo_results[0].chunk_id == "chk-ceo-01"

    # 2. Test Market retrieval (domain="market")
    mkt_results = retrieval_service.retrieve_for_market("retail trade growth", limit=5)
    assert len(mkt_results) == 1
    assert mkt_results[0].domain == "market"
    assert mkt_results[0].chunk_id == "chk-mkt-01"

    # 3. Test Customer retrieval (domain="customers")
    cust_results = retrieval_service.retrieve_for_customer("grocery curbside satisfaction", limit=5)
    assert len(cust_results) == 1
    assert cust_results[0].domain == "customers"
    assert cust_results[0].chunk_id == "chk-cust-01"

    # 4. Test Competitor retrieval (domain="competitors")
    comp_results = retrieval_service.retrieve_for_competitor("Target pricing strategy", limit=5)
    assert len(comp_results) == 1
    assert comp_results[0].domain == "competitors"
    assert comp_results[0].chunk_id == "chk-comp-01"

    # 5. Test Finance retrieval (searches finance, company, and sales domains)
    fin_results = retrieval_service.retrieve_for_finance("operating income growth", limit=5)
    assert len(fin_results) == 2
    fin_chunk_ids = {r.chunk_id for r in fin_results}
    assert fin_chunk_ids == {"chk-ceo-01", "chk-fin-01"}
    fin_domains = {r.domain for r in fin_results}
    assert fin_domains == {"company", "finance"}
    # Verify non-finance domains (market, customers, competitors) are excluded
    assert not any(r.domain in {"market", "customers", "competitors"} for r in fin_results)


def test_finance_retrieves_company_domain_10k_revenue_evidence() -> None:
    """Finance role must retrieve relevant company-domain 10-K evidence.

    Regression test proving:
    retrieve_for_finance("What was Walmart total revenue for fiscal year 2024 in US dollars?")
    can retrieve existing Walmart company-domain 10-K evidence from the shared Qdrant collection.
    """
    provider = MockEmbeddingProvider(dimension=768)
    vector_store = VectorStoreService(
        collection_name="test_finance_10k_regression",
        embedding_provider=provider,
        in_memory=True,
    )
    vector_store.ensure_collection(dimension=768)

    # Ingest chunks mirroring production Walmart 10-K (staged under domain='company')
    chunks = [
        ProcessedChunk(
            chunk_id="chk-wmt-10k-rev",
            document_id="DOC-WMT-SEC-10K-FY2024",
            source_id="WMT-SEC-10K-FY2024",
            chunk_index=42,
            page_number=14,
            text_content="Total revenue was $648.1 billion for fiscal 2024, an increase of 6.0% in US dollars.",
            token_count=18,
            provenance_class="REAL_PUBLIC_DATA",
            domain="company",
        ),
        ProcessedChunk(
            chunk_id="chk-other-market",
            document_id="doc-market",
            source_id="US-CENSUS-MRTS",
            chunk_index=0,
            page_number=1,
            text_content="U.S. retail sales trend indicators.",
            token_count=6,
            provenance_class="REAL_PUBLIC_DATA",
            domain="market",
        ),
    ]
    embeddings = [provider.embed_text(c.text_content) for c in chunks]
    vector_store.index_chunks(chunks=chunks, embeddings=embeddings)

    retrieval_service = KnowledgeBaseRetrievalService(
        vector_store=vector_store,
        embedding_provider=provider,
    )

    query = "What was Walmart total revenue for fiscal year 2024 in US dollars?"

    # 1. Finance retrieval MUST retrieve the company-domain 10-K chunk
    fin_results = retrieval_service.retrieve_for_finance(query, limit=5)
    assert len(fin_results) == 1
    assert fin_results[0].chunk_id == "chk-wmt-10k-rev"
    assert fin_results[0].domain == "company"
    assert fin_results[0].provenance_class == "REAL_PUBLIC_DATA"
    assert "648.1 billion" in fin_results[0].text

    # 2. CEO retrieval continues to work for company domain
    ceo_results = retrieval_service.retrieve_for_ceo(query, limit=5)
    assert len(ceo_results) == 1
    assert ceo_results[0].chunk_id == "chk-wmt-10k-rev"

    # 3. Market retrieval does NOT retrieve company domain
    mkt_results = retrieval_service.retrieve_for_market(query, limit=5)
    assert len(mkt_results) == 1
    assert mkt_results[0].domain == "market"
    assert mkt_results[0].chunk_id == "chk-other-market"


def test_citation_formatting() -> None:
    res = SearchResult(
        chunk_id="chk-001",
        document_id="WMT-10K-FY24",
        source_id="WMT-SEC-10K-FY2024",
        score=0.92,
        text_content="Net sales reached $642.6B.",
        page_number=14,
        provenance_class="REAL_PUBLIC_DATA",
        domain="finance",
        title="Walmart Form 10-K",
    )

    citation = format_citation(res)
    assert "Walmart Form 10-K" in citation
    assert "WMT-SEC-10K-FY2024" in citation
    assert "p. 14" in citation
    assert "REAL_PUBLIC_DATA" in citation
