from __future__ import annotations

import logging
from typing import Any, Optional

from backend.app.core.config import Settings
from backend.app.services.vector.embeddings import EmbeddingProvider, LocalHashEmbeddingProvider, cosine_similarity


logger = logging.getLogger(__name__)


class LocalSourceChunkIndex:
    def __init__(self, embedding_provider: Optional[EmbeddingProvider] = None) -> None:
        self.embedding_provider = embedding_provider or LocalHashEmbeddingProvider()
        self.embedding_model = getattr(self.embedding_provider, "cache_key", self.embedding_provider.__class__.__name__)
        self._items: dict[str, dict[str, Any]] = {}
        self._vectors: dict[str, list[float]] = {}

    def upsert(
        self,
        *,
        source_chunk_id: str,
        subject_id: str,
        content_text: str,
        content_hash: str,
        vector: Optional[list[float]] = None,
    ) -> Optional[list[float]]:
        self._items[source_chunk_id] = {
            "source_chunk_id": source_chunk_id,
            "subject_id": subject_id,
            "content_hash": content_hash,
        }
        try:
            resolved_vector = vector or self.embedding_provider.embed(content_text)
            self._vectors[source_chunk_id] = resolved_vector
            return resolved_vector
        except Exception:
            logger.exception("Failed to embed source chunk for vector search.")
            return None

    def search(
        self,
        *,
        query: str,
        subject_id: str,
        limit: int,
        query_vector: Optional[list[float]] = None,
    ) -> list[dict[str, Any]]:
        try:
            resolved_query_vector = query_vector or self.embedding_provider.embed(query)
        except Exception:
            logger.exception("Failed to embed source chunk query for vector search.")
            return []

        results = []
        for source_chunk_id, item in self._items.items():
            if item["subject_id"] != subject_id:
                continue

            vector = self._vectors.get(source_chunk_id)
            semantic_score = cosine_similarity(resolved_query_vector, vector) if vector else 0.0
            if semantic_score <= 0:
                continue
            results.append({**item, "score": semantic_score})

        return sorted(results, key=lambda entry: entry["score"], reverse=True)[:limit]


class RemoteQdrantSourceChunkIndex:
    def __init__(
        self,
        *,
        url: str,
        api_key: Optional[str],
        collection_name: str,
        embedding_provider: EmbeddingProvider,
        query_limit: int = 64,
    ) -> None:
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams
        except ModuleNotFoundError as exc:
            raise RuntimeError("Qdrant source chunk backend requires the qdrant-client Python package.") from exc

        client_kwargs: dict[str, str] = {}
        if api_key:
            client_kwargs["api_key"] = api_key

        self.client = QdrantClient(url=url, **client_kwargs)
        self.collection_name = collection_name
        self.embedding_provider = embedding_provider
        self.embedding_model = getattr(self.embedding_provider, "cache_key", self.embedding_provider.__class__.__name__)
        self.query_limit = query_limit
        self._models = {
            "Distance": Distance,
            "FieldCondition": FieldCondition,
            "Filter": Filter,
            "MatchValue": MatchValue,
            "PointStruct": PointStruct,
            "VectorParams": VectorParams,
        }
        self._collection_ready = False

    def upsert(
        self,
        *,
        source_chunk_id: str,
        subject_id: str,
        content_text: str,
        content_hash: str,
        vector: Optional[list[float]] = None,
    ) -> Optional[list[float]]:
        try:
            resolved_vector = vector or self.embedding_provider.embed(content_text)
            self._ensure_collection(vector_size=len(resolved_vector))
            point = self._models["PointStruct"](
                id=source_chunk_id,
                vector=resolved_vector,
                payload={
                    "source_chunk_id": source_chunk_id,
                    "subject_id": subject_id,
                    "content_hash": content_hash,
                    "embedding_model": self.embedding_model,
                },
            )
            self.client.upsert(
                collection_name=self.collection_name,
                wait=True,
                points=[point],
            )
            return resolved_vector
        except Exception:
            logger.exception("Failed to upsert source chunk into Qdrant.")
            return None

    def search(
        self,
        *,
        query: str,
        subject_id: str,
        limit: int,
        query_vector: Optional[list[float]] = None,
    ) -> list[dict[str, Any]]:
        try:
            resolved_query_vector = query_vector or self.embedding_provider.embed(query)
            self._ensure_collection(vector_size=len(resolved_query_vector))
            points = self.client.query_points(
                collection_name=self.collection_name,
                query=resolved_query_vector,
                query_filter=self._models["Filter"](
                    must=[
                        self._models["FieldCondition"](
                            key="subject_id",
                            match=self._models["MatchValue"](value=subject_id),
                        )
                    ]
                ),
                limit=min(limit, self.query_limit),
                with_payload=True,
            ).points
        except Exception:
            logger.exception("Failed to search Qdrant source chunk index.")
            return []

        return [
            {
                **(point.payload or {}),
                "score": float(point.score),
            }
            for point in points
            if point.payload and point.payload.get("source_chunk_id")
        ]

    def _ensure_collection(self, *, vector_size: int) -> None:
        if self._collection_ready:
            return

        collection_exists = getattr(self.client, "collection_exists", None)
        if callable(collection_exists) and collection_exists(self.collection_name):
            self._collection_ready = True
            return

        if not callable(collection_exists):
            try:
                self.client.get_collection(self.collection_name)
                self._collection_ready = True
                return
            except Exception:
                pass

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=self._models["VectorParams"](
                size=vector_size,
                distance=self._models["Distance"].COSINE,
            ),
        )
        self._collection_ready = True


def build_source_chunk_index(
    settings: Settings,
    *,
    embedding_provider: Optional[EmbeddingProvider] = None,
) -> LocalSourceChunkIndex | RemoteQdrantSourceChunkIndex:
    resolved_embedding_provider = embedding_provider or LocalHashEmbeddingProvider()
    if settings.vector_backend.lower() == "qdrant" and settings.qdrant_url:
        return RemoteQdrantSourceChunkIndex(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
            collection_name=settings.qdrant_source_chunk_collection,
            embedding_provider=resolved_embedding_provider,
            query_limit=settings.rag_source_chunk_limit * settings.rag_source_chunk_candidate_multiplier,
        )

    return LocalSourceChunkIndex(embedding_provider=resolved_embedding_provider)
