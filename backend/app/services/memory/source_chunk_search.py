from __future__ import annotations

import logging
from typing import Any

from backend.app.repositories.memory_repository import MemoryRepository, tokenize_query
from backend.app.services.vector.embeddings import EmbeddingProvider, LocalHashEmbeddingProvider, cosine_similarity
from backend.app.services.vector.source_chunk_index import LocalSourceChunkIndex


DEFAULT_SOURCE_CHUNK_LIMIT = 4
DEFAULT_SOURCE_CHUNK_SCAN_LIMIT = 200
DEFAULT_SOURCE_CHUNK_CANDIDATE_MULTIPLIER = 12
logger = logging.getLogger(__name__)


class SourceChunkSearchService:
    def __init__(
        self,
        *,
        repo: MemoryRepository,
        embedding_provider: EmbeddingProvider | None = None,
        vector_index: Any | None = None,
        default_limit: int = DEFAULT_SOURCE_CHUNK_LIMIT,
        scan_limit: int = DEFAULT_SOURCE_CHUNK_SCAN_LIMIT,
        candidate_multiplier: int = DEFAULT_SOURCE_CHUNK_CANDIDATE_MULTIPLIER,
    ) -> None:
        self.repo = repo
        self.embedding_provider = embedding_provider or LocalHashEmbeddingProvider()
        self.embedding_model = getattr(self.embedding_provider, "cache_key", self.embedding_provider.__class__.__name__)
        self.vector_index = vector_index or LocalSourceChunkIndex(embedding_provider=self.embedding_provider)
        self.default_limit = default_limit
        self.scan_limit = scan_limit
        self.candidate_multiplier = candidate_multiplier

    def search(
        self,
        *,
        query: str,
        subject_id: str,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        resolved_limit = limit or self.default_limit
        candidate_limit = min(self.scan_limit, max(resolved_limit, resolved_limit * self.candidate_multiplier))
        try:
            query_vector = self.embedding_provider.embed(query)
        except Exception:
            logger.exception("Failed to embed source chunk query; falling back to lexical source chunk recall.")
            query_vector = []
        terms = tokenize_query(query)
        candidates = self._candidate_chunks(
            query=query,
            subject_id=subject_id,
            limit=candidate_limit,
        )
        for chunk in candidates:
            try:
                self._upsert_chunk_vector(chunk)
            except Exception:
                logger.exception("Failed to upsert source chunk vector during search.")

        vector_hits = []
        if query_vector:
            vector_hits = self.vector_index.search(
                query=query,
                subject_id=subject_id,
                limit=candidate_limit,
                query_vector=query_vector,
            )
        vector_scores = {
            str(hit["source_chunk_id"]): float(hit.get("score", 0.0))
            for hit in vector_hits
            if hit.get("source_chunk_id")
        }
        chunks_by_id = {chunk.id: chunk for chunk in candidates}
        chunks_by_id.update(
            self.repo.get_source_chunks_by_ids(
                list(vector_scores.keys()),
                subject_id=subject_id,
            )
        )

        ranked = []
        for chunk in chunks_by_id.values():
            semantic_score = vector_scores.get(chunk.id)
            if semantic_score is None:
                if query_vector:
                    chunk_vector = self._get_or_create_chunk_vector(chunk)
                    semantic_score = cosine_similarity(query_vector, chunk_vector)
                else:
                    semantic_score = 0.0
            text = chunk.content_text.lower()
            lexical_score = sum(1 for term in terms if term in text)
            score = semantic_score + lexical_score * 0.35
            if score <= 0:
                continue
            ranked.append(
                {
                    "id": chunk.id,
                    "source_name": chunk.source_name,
                    "speaker": chunk.speaker,
                    "content_text": chunk.content_text,
                    "raw_timestamp": chunk.raw_timestamp,
                    "score": score,
                }
            )

        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:resolved_limit]

    def _candidate_chunks(self, *, query: str, subject_id: str, limit: int):
        lexical_candidates = self.repo.search_source_chunks_text(
            query=query,
            subject_id=subject_id,
            limit=limit,
        )
        if len(lexical_candidates) >= limit:
            return lexical_candidates

        seen_ids = {chunk.id for chunk in lexical_candidates}
        candidates = list(lexical_candidates)
        for chunk in self.repo.list_source_chunks_for_persona(subject_id=subject_id, limit=limit):
            if chunk.id in seen_ids:
                continue
            candidates.append(chunk)
            seen_ids.add(chunk.id)
            if len(candidates) >= limit:
                break
        return candidates

    def index_chunks(self, chunks) -> int:
        indexed = 0
        for chunk in chunks:
            try:
                self._upsert_chunk_vector(chunk)
                indexed += 1
            except Exception:
                logger.exception("Failed to index source chunk for vector search.")
        return indexed

    def _upsert_chunk_vector(self, chunk) -> None:
        vector = self._get_or_create_chunk_vector(chunk)
        self.vector_index.upsert(
            source_chunk_id=chunk.id,
            subject_id=chunk.subject_id,
            content_text=chunk.content_text,
            content_hash=chunk.content_hash,
            vector=vector,
        )

    def _get_or_create_chunk_vector(self, chunk) -> list[float]:
        cached_vector = self.repo.get_source_chunk_embedding(
            source_chunk_id=chunk.id,
            embedding_model=self.embedding_model,
            content_hash=chunk.content_hash,
        )
        if cached_vector is not None:
            return cached_vector

        vector = self.embedding_provider.embed(chunk.content_text)
        self.repo.upsert_source_chunk_embedding(
            source_chunk_id=chunk.id,
            embedding_model=self.embedding_model,
            content_hash=chunk.content_hash,
            vector=vector,
        )
        return vector
