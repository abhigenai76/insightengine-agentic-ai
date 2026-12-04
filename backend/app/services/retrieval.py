"""Shared role-oriented retrieval service for InsightEngine.

Implements role-specific retrieval views over ONE unified Walmart Enterprise Knowledge Base:
- retrieve_for_ceo()         — strategic context, annual reports, operating models
- retrieve_for_market()      — retail trends, consumer indices, market indicators
- retrieve_for_customer()    — customer reviews, feedback themes, ratings
- retrieve_for_competitor()  — competitor positioning, pricing disclosures
- retrieve_for_finance()     — SEC 10-K / 10-Q financial discussions and filings

All methods query the SAME Qdrant collection ('walmart_knowledge_base') using role-specific
domain and metadata filters. No per-agent databases exist.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Union

from app.services.embeddings import BaseEmbeddingProvider, get_embedding_provider
from app.services.vector_store import SearchResult, VectorStoreService


@dataclass
class RetrievedEvidence:
    """A cited evidence passage retrieved from the shared Walmart Knowledge Base."""

    chunk_id: str
    document_id: str
    source_id: str
    text: str
    page_number: Optional[int]
    relevance_score: float
    provenance_class: str
    domain: str
    industry: Optional[str] = None
    title: Optional[str] = None
    source_url: Optional[str] = None
    citation: str = ""


def format_citation(result: SearchResult) -> str:
    """Format a citation string adhering to provenance display rules."""
    title_str = result.title or result.document_id
    page_str = f", p. {result.page_number}" if result.page_number else ""
    return f"[{title_str} ({result.source_id}){page_str} — {result.provenance_class}]"


class KnowledgeBaseRetrievalService:
    """Role-oriented retrieval interface over the shared Walmart Knowledge Base."""

    def __init__(
        self,
        vector_store: Optional[VectorStoreService] = None,
        embedding_provider: Optional[BaseEmbeddingProvider] = None,
        collection_name: Optional[str] = None,
    ):
        self.embedding_provider = embedding_provider or get_embedding_provider()
        if vector_store:
            self.vector_store = vector_store
        else:
            self.vector_store = VectorStoreService(
                collection_name=collection_name,
                embedding_provider=self.embedding_provider,
            )

    def _execute_retrieval(
        self,
        query: str,
        limit: int,
        domain: Optional[Union[str, List[str]]] = None,
        provenance_class: Optional[str] = "REAL_PUBLIC_DATA",
        industry: Optional[Union[str, List[str]]] = None,
    ) -> List[RetrievedEvidence]:
        """Generate query embedding and perform filtered vector search."""
        query_vec = self.embedding_provider.embed_text(query)
        hits = self.vector_store.search(
            query_vector=query_vec,
            limit=limit,
            domain=domain,
            provenance_class=provenance_class,
            industry=industry,
        )

        evidence_list: List[RetrievedEvidence] = []
        for hit in hits:
            evidence_list.append(
                RetrievedEvidence(
                    chunk_id=hit.chunk_id,
                    document_id=hit.document_id,
                    source_id=hit.source_id,
                    text=hit.text_content,
                    page_number=hit.page_number,
                    relevance_score=hit.score,
                    provenance_class=hit.provenance_class,
                    domain=hit.domain,
                    industry=hit.industry,
                    title=hit.title,
                    source_url=hit.source_url,
                    citation=format_citation(hit),
                )
            )
        return evidence_list

    def retrieve_for_ceo(self, query: str, limit: int = 5) -> List[RetrievedEvidence]:
        """Retrieve strategic company disclosures, operating models, and annual report context."""
        return self._execute_retrieval(query=query, limit=limit, domain="company")

    def retrieve_for_market(self, query: str, limit: int = 5) -> List[RetrievedEvidence]:
        """Retrieve macroeconomic indicators, retail industry trends, and census statistics."""
        return self._execute_retrieval(query=query, limit=limit, domain="market")

    def retrieve_for_customer(self, query: str, limit: int = 5) -> List[RetrievedEvidence]:
        """Retrieve customer review feedback, sentiment evidence, and product satisfaction."""
        return self._execute_retrieval(query=query, limit=limit, domain="customers")

    def retrieve_for_competitor(self, query: str, limit: int = 5) -> List[RetrievedEvidence]:
        """Retrieve competitor positioning, public competitor filings, and pricing disclosures."""
        return self._execute_retrieval(query=query, limit=limit, domain="competitors")

    def retrieve_for_finance(self, query: str, limit: int = 5) -> List[RetrievedEvidence]:
        """Retrieve SEC 10-K, 10-Q management discussions, segment reports, and financial disclosures."""
        return self._execute_retrieval(query=query, limit=limit, domain=["finance", "company", "sales"])

    def retrieve_general(
        self,
        query: str,
        limit: int = 5,
        domain: Optional[Union[str, List[str]]] = None,
        industry: Optional[Union[str, List[str]]] = None,
    ) -> List[RetrievedEvidence]:
        """Retrieve across the unified knowledge base with optional domain and industry filter."""
        return self._execute_retrieval(query=query, limit=limit, domain=domain, industry=industry)

    def retrieve_for_automotive(
        self,
        query: str,
        limit: int = 5,
        domain: Optional[Union[str, List[str]]] = None,
    ) -> List[RetrievedEvidence]:
        """Retrieve automotive knowledge base evidence with mandatory automotive industry filter."""
        return self._execute_retrieval(query=query, limit=limit, domain=domain, industry="automotive")
