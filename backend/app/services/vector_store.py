"""Qdrant vector store management service for InsightEngine.

Manages collection configuration, dimension verification, payload indexing,
and semantic vector retrieval for the unified Walmart Enterprise Knowledge Base.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from qdrant_client.http.exceptions import UnexpectedResponse

from app.core.config import settings
from app.core.logging import logger
from app.ingestion.processors.documents import ProcessedChunk
from app.services.embeddings import BaseEmbeddingProvider


@dataclass
class SearchResult:
    """Represents a retrieved document chunk from Qdrant semantic search."""

    chunk_id: str
    document_id: str
    source_id: str
    score: float
    text_content: str
    page_number: Optional[int]
    provenance_class: str
    domain: str
    industry: Optional[str] = None
    title: Optional[str] = None
    source_url: Optional[str] = None


class VectorStoreService:
    """Manages Qdrant vector storage for semantic retrieval."""

    def __init__(
        self,
        client: Optional[QdrantClient] = None,
        collection_name: Optional[str] = None,
        embedding_provider: Optional[BaseEmbeddingProvider] = None,
        in_memory: bool = False,
    ):
        self.collection_name = collection_name or settings.qdrant_collection_name or "walmart_knowledge_base"
        self.embedding_provider = embedding_provider

        if in_memory:
            self.client = QdrantClient(":memory:")
        elif client:
            self.client = client
        else:
            self.client = QdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key,
                timeout=10.0,
            )

    def ensure_collection(self, dimension: Optional[int] = None) -> None:
        """Create the collection if it does not exist, or verify its dimension if it does.

        Raises ValueError if the existing collection has a conflicting vector size.
        """
        target_dim = dimension or (self.embedding_provider.dimension if self.embedding_provider else settings.embedding_dimension)

        collections = self.client.get_collections().collections
        exists = any(c.name == self.collection_name for c in collections)

        if exists:
            info = self.client.get_collection(self.collection_name)
            # Inspect configured vector size
            vectors_config = info.config.params.vectors
            if isinstance(vectors_config, qmodels.VectorParams):
                existing_dim = vectors_config.size
            elif isinstance(vectors_config, dict) and "" in vectors_config:
                existing_dim = vectors_config[""].size
            else:
                existing_dim = target_dim

            if existing_dim != target_dim:
                raise ValueError(
                    f"Dimension Conflict: Qdrant collection '{self.collection_name}' already exists "
                    f"with vector dimension {existing_dim}, but the active embedding model produces {target_dim}. "
                    "Cannot silently overwrite or destroy data. Please resolve the collection conflict."
                )
            logger.info("Qdrant collection '%s' verified (dim=%d)", self.collection_name, existing_dim)
        else:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=qmodels.VectorParams(
                    size=target_dim,
                    distance=qmodels.Distance.COSINE,
                ),
            )
            logger.info("Created Qdrant collection '%s' (dim=%d, distance=COSINE)", self.collection_name, target_dim)

            # Create payload indices for role-oriented filtering
            for field in ("source_id", "domain", "provenance_class", "document_id", "industry"):
                try:
                    self.client.create_payload_index(
                        collection_name=self.collection_name,
                        field_name=field,
                        field_schema=qmodels.PayloadSchemaType.KEYWORD,
                    )
                except Exception as exc:
                    logger.warning("Could not create payload index for '%s': %s", field, exc)

    @staticmethod
    def chunk_id_to_point_id(chunk_id: str) -> str:
        """Deterministically map a chunk_id string to a valid UUID string for Qdrant point ID."""
        import uuid
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, chunk_id))

    def get_vectors_by_chunk_ids(self, chunk_ids: List[str]) -> Dict[str, List[float]]:
        """Retrieve stored embedding vectors from Qdrant for given chunk IDs."""
        if not chunk_ids:
            return {}
        point_id_to_chunk_id = {self.chunk_id_to_point_id(cid): cid for cid in chunk_ids}
        try:
            records = self.client.retrieve(
                collection_name=self.collection_name,
                ids=list(point_id_to_chunk_id.keys()),
                with_vectors=True,
            )
        except Exception as exc:
            logger.warning("Could not retrieve vectors by chunk IDs from Qdrant: %s", exc)
            return {}

        result: Dict[str, List[float]] = {}
        for record in records:
            cid = point_id_to_chunk_id.get(str(record.id))
            if cid and record.vector:
                vec = record.vector if isinstance(record.vector, list) else getattr(record.vector, "values", None)
                if vec is not None:
                    result[cid] = list(vec)
        return result

    def index_chunks(
        self,
        chunks: List[ProcessedChunk],
        embeddings: List[List[float]],
        document_titles: Optional[Dict[str, str]] = None,
        source_urls: Optional[Dict[str, str]] = None,
    ) -> int:
        """Upsert document chunks and their embeddings into Qdrant."""
        if len(chunks) != len(embeddings):
            raise ValueError(f"Mismatch: {len(chunks)} chunks vs {len(embeddings)} embeddings")

        if not chunks:
            return 0

        # Validate vector size against the first embedding
        if embeddings and len(embeddings[0]) > 0:
            self.ensure_collection(dimension=len(embeddings[0]))

        points: List[qmodels.PointStruct] = []
        document_titles = document_titles or {}
        source_urls = source_urls or {}

        for idx, (chunk, vector) in enumerate(zip(chunks, embeddings)):
            title = document_titles.get(chunk.document_id, "")
            s_url = source_urls.get(chunk.source_id, "")

            point_uuid = self.chunk_id_to_point_id(chunk.chunk_id)

            payload = {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "source_id": chunk.source_id,
                "chunk_index": chunk.chunk_index,
                "page_number": chunk.page_number,
                "text_content": chunk.text_content,
                "token_count": chunk.token_count,
                "provenance_class": chunk.provenance_class,
                "domain": chunk.domain,
                "industry": getattr(chunk, "industry", "retail"),
                "title": title,
                "source_url": s_url,
            }

            points.append(
                qmodels.PointStruct(
                    id=point_uuid,
                    vector=vector,
                    payload=payload,
                )
            )


        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )
        logger.info("Indexed %d chunks into Qdrant collection '%s'", len(points), self.collection_name)
        return len(points)

    def search(
        self,
        query_vector: List[float],
        limit: int = 5,
        domain: Optional[Union[str, List[str]]] = None,
        source_id: Optional[str] = None,
        provenance_class: Optional[str] = None,
        industry: Optional[Union[str, List[str]]] = None,
    ) -> List[SearchResult]:
        """Perform semantic retrieval with optional role and provenance filters."""
        filter_conditions = []

        if domain:
            if isinstance(domain, (list, tuple, set)):
                domain_list = [d for d in domain if d]
                if len(domain_list) == 1:
                    filter_conditions.append(
                        qmodels.FieldCondition(
                            key="domain",
                            match=qmodels.MatchValue(value=domain_list[0]),
                        )
                    )
                elif len(domain_list) > 1:
                    filter_conditions.append(
                        qmodels.FieldCondition(
                            key="domain",
                            match=qmodels.MatchAny(any=domain_list),
                        )
                    )
            else:
                filter_conditions.append(
                    qmodels.FieldCondition(
                        key="domain",
                        match=qmodels.MatchValue(value=domain),
                    )
                )

        if source_id:
            filter_conditions.append(
                qmodels.FieldCondition(
                    key="source_id",
                    match=qmodels.MatchValue(value=source_id),
                )
            )

        if provenance_class:
            filter_conditions.append(
                qmodels.FieldCondition(
                    key="provenance_class",
                    match=qmodels.MatchValue(value=provenance_class),
                )
            )

        if industry:
            if isinstance(industry, (list, tuple, set)):
                ind_list = [i for i in industry if i]
                if len(ind_list) == 1:
                    filter_conditions.append(
                        qmodels.FieldCondition(
                            key="industry",
                            match=qmodels.MatchValue(value=ind_list[0]),
                        )
                    )
                elif len(ind_list) > 1:
                    filter_conditions.append(
                        qmodels.FieldCondition(
                            key="industry",
                            match=qmodels.MatchAny(any=ind_list),
                        )
                    )
            else:
                filter_conditions.append(
                    qmodels.FieldCondition(
                        key="industry",
                        match=qmodels.MatchValue(value=industry),
                    )
                )

        query_filter = qmodels.Filter(must=filter_conditions) if filter_conditions else None

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True,
        )

        search_results: List[SearchResult] = []
        for hit in response.points:
            payload = hit.payload or {}
            search_results.append(
                SearchResult(
                    chunk_id=payload.get("chunk_id", str(hit.id)),
                    document_id=payload.get("document_id", ""),
                    source_id=payload.get("source_id", ""),
                    score=float(hit.score),
                    text_content=payload.get("text_content", ""),
                    page_number=payload.get("page_number"),
                    provenance_class=payload.get("provenance_class", "REAL_PUBLIC_DATA"),
                    domain=payload.get("domain", ""),
                    industry=payload.get("industry"),
                    title=payload.get("title"),
                    source_url=payload.get("source_url"),
                )
            )

        return search_results

