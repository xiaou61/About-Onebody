from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from backend.app.core.config import Settings
from backend.app.repositories.memory_repository import tokenize_query
from backend.app.services.vector.embeddings import EmbeddingProvider, LocalHashEmbeddingProvider, cosine_similarity


logger = logging.getLogger(__name__)

SHARED_AGENT_SCOPE = "__shared__"


class QdrantMemoryIndex:
    """Local fallback that mimics a tiny subset of Qdrant behavior.

    This keeps the service boundary stable while we are still in a local-only
    environment. Once the real Qdrant client is introduced, callers should not
    need to change.
    """

    def __init__(self, embedding_provider: Optional[EmbeddingProvider] = None) -> None:
        self.embedding_provider = embedding_provider or LocalHashEmbeddingProvider()
        self.embedding_model = getattr(self.embedding_provider, "cache_key", self.embedding_provider.__class__.__name__)
        self._items: Dict[str, Dict[str, Any]] = {}
        self._vectors: Dict[str, list[float]] = {}

    def upsert(
        self,
        *,
        memory_id: str,
        summary: str,
        persona_core_id: str,
        agent_id: Optional[str],
        importance: float,
        vector: Optional[list[float]] = None,
    ) -> Optional[list[float]]:
        self._items[memory_id] = {
            "memory_id": memory_id,
            "summary": summary,
            "persona_core_id": persona_core_id,
            "agent_id": agent_id,
            "importance": importance,
        }
        try:
            resolved_vector = vector or self.embedding_provider.embed(summary)
            self._vectors[memory_id] = resolved_vector
            return resolved_vector
        except Exception:
            logger.exception("Failed to embed memory summary for vector search.")
            return None

    def has_scope(self, *, persona_core_id: str, agent_id: Optional[str]) -> bool:
        for item in self._items.values():
            if item["persona_core_id"] != persona_core_id:
                continue
            if item["agent_id"] in (None, agent_id):
                return True
        return False

    def search(self, *, query: str, persona_core_id: str, agent_id: Optional[str]) -> List[Dict[str, Any]]:
        terms = tokenize_query(query)
        results: List[Dict[str, Any]] = []
        try:
            query_vector = self.embedding_provider.embed(query)
        except Exception:
            logger.exception("Failed to embed query for vector search.")
            query_vector = []

        for item in self._items.values():
            if item["persona_core_id"] != persona_core_id:
                continue
            if item["agent_id"] not in (None, agent_id):
                continue

            lexical_score = 0
            summary = str(item["summary"]).lower()
            for term in terms:
                if term in summary:
                    lexical_score += 1

            vector = self._vectors.get(str(item["memory_id"]))
            semantic_score = cosine_similarity(query_vector, vector) if vector else 0.0
            score = semantic_score + lexical_score * 0.25 + item["importance"]

            if lexical_score > 0 or semantic_score > 0:
                results.append({**item, "score": score})

        return sorted(results, key=lambda entry: entry["score"], reverse=True)


class RemoteQdrantMemoryIndex:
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
            raise RuntimeError("Qdrant vector backend requires the qdrant-client Python package.") from exc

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
        memory_id: str,
        summary: str,
        persona_core_id: str,
        agent_id: Optional[str],
        importance: float,
        vector: Optional[list[float]] = None,
    ) -> Optional[list[float]]:
        try:
            resolved_vector = vector or self.embedding_provider.embed(summary)
            self._ensure_collection(vector_size=len(resolved_vector))
            point = self._models["PointStruct"](
                id=memory_id,
                vector=resolved_vector,
                payload={
                    "memory_id": memory_id,
                    "summary": summary,
                    "persona_core_id": persona_core_id,
                    "agent_id": agent_id or SHARED_AGENT_SCOPE,
                    "importance": importance,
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
            logger.exception("Failed to upsert memory summary into Qdrant.")
            return None

    def has_scope(self, *, persona_core_id: str, agent_id: Optional[str]) -> bool:
        return True

    def search(self, *, query: str, persona_core_id: str, agent_id: Optional[str]) -> List[Dict[str, Any]]:
        try:
            query_vector = self.embedding_provider.embed(query)
        except Exception:
            logger.exception("Failed to embed query for Qdrant vector search.")
            return []

        try:
            self._ensure_collection(vector_size=len(query_vector))
            results = self._query_scope(
                query_vector=query_vector,
                persona_core_id=persona_core_id,
                agent_scope=SHARED_AGENT_SCOPE,
            )
            if agent_id is not None:
                results.extend(
                    self._query_scope(
                        query_vector=query_vector,
                        persona_core_id=persona_core_id,
                        agent_scope=agent_id,
                    )
                )
        except Exception:
            logger.exception("Failed to search Qdrant memory index.")
            return []

        merged: dict[str, Dict[str, Any]] = {}
        for item in results:
            memory_id = str(item["memory_id"])
            if memory_id not in merged or float(item["score"]) > float(merged[memory_id]["score"]):
                merged[memory_id] = item
        return sorted(merged.values(), key=lambda entry: entry["score"], reverse=True)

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

    def _query_scope(
        self,
        *,
        query_vector: list[float],
        persona_core_id: str,
        agent_scope: str,
    ) -> List[Dict[str, Any]]:
        filter_payload = self._models["Filter"](
            must=[
                self._models["FieldCondition"](
                    key="persona_core_id",
                    match=self._models["MatchValue"](value=persona_core_id),
                ),
                self._models["FieldCondition"](
                    key="agent_id",
                    match=self._models["MatchValue"](value=agent_scope),
                ),
            ]
        )
        points = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=filter_payload,
            limit=self.query_limit,
            with_payload=True,
        ).points
        return [
            {
                **(point.payload or {}),
                "score": float(point.score),
            }
            for point in points
            if point.payload and point.payload.get("memory_id")
        ]


def build_memory_index(
    settings: Settings,
    *,
    embedding_provider: Optional[EmbeddingProvider] = None,
) -> QdrantMemoryIndex | RemoteQdrantMemoryIndex:
    resolved_embedding_provider = embedding_provider or LocalHashEmbeddingProvider()
    if settings.vector_backend.lower() == "qdrant" and settings.qdrant_url:
        return RemoteQdrantMemoryIndex(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
            collection_name=settings.qdrant_collection,
            embedding_provider=resolved_embedding_provider,
            query_limit=settings.rag_memory_limit * 4,
        )

    return QdrantMemoryIndex(embedding_provider=resolved_embedding_provider)
