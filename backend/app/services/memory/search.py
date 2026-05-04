from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from backend.app.repositories.memory_repository import MemoryRepository, hash_memory_summary
from backend.app.repositories.memory_repository import tokenize_query
from backend.app.schemas.memory import MemoryCreate, MemoryHit
from backend.app.services.vector.qdrant_client import QdrantMemoryIndex


DEFAULT_SEARCH_LIMIT = 8
DEFAULT_EVIDENCE_LIMIT_PER_MEMORY = 2


def coerce_datetime(value: Optional[object]) -> Optional[datetime]:
    if value is None or isinstance(value, datetime):
        return value

    if isinstance(value, str):
        normalized = value.strip()
        if not normalized:
            return None

        try:
            return datetime.fromisoformat(normalized.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return None

    return None


class MemorySearchService:
    def __init__(
        self,
        repo: MemoryRepository,
        vector_index: Optional[QdrantMemoryIndex] = None,
        *,
        default_limit: int = DEFAULT_SEARCH_LIMIT,
        evidence_limit_per_memory: int = DEFAULT_EVIDENCE_LIMIT_PER_MEMORY,
    ) -> None:
        self.repo = repo
        self.vector_index = vector_index or QdrantMemoryIndex()
        self.default_limit = default_limit
        self.evidence_limit_per_memory = evidence_limit_per_memory

    def index(
        self,
        *,
        user_id: str,
        subject_id: str,
        persona_core_id: str,
        agent_id: Optional[str],
        memory_type: str,
        summary: str,
        importance: float = 0.5,
        confidence: float = 0.5,
        happened_at: Optional[datetime] = None,
        valid_from: Optional[datetime] = None,
        valid_to: Optional[datetime] = None,
        evidence_refs: Optional[List[Dict[str, Optional[str]]]] = None,
    ) -> MemoryHit:
        payload = MemoryCreate(
            user_id=user_id,
            subject_id=subject_id,
            persona_core_id=persona_core_id,
            agent_id=agent_id,
            memory_type=memory_type,
            summary=summary,
            importance=importance,
            confidence=confidence,
            happened_at=happened_at,
            valid_from=valid_from,
            valid_to=valid_to,
        )
        normalized_evidences = []
        for ref in evidence_refs or []:
            created_at = ref.get("created_at")
            normalized_evidences.append(
                {
                    "evidence_type": ref.get("evidence_type"),
                    "source_id": ref.get("source_id"),
                    "label": ref.get("label"),
                    "excerpt": ref.get("excerpt"),
                    "created_at": coerce_datetime(created_at),
                }
            )

        item = self.repo.create_or_merge(**payload.model_dump(), evidence_refs=normalized_evidences)
        self._upsert_vector_for_item(item)
        return MemoryHit.model_validate(item)

    def search(
        self,
        *,
        query: str,
        persona_core_id: str,
        agent_id: Optional[str],
        limit: Optional[int] = None,
    ) -> List[MemoryHit]:
        resolved_limit = limit or self.default_limit
        terms = tokenize_query(query)
        self._ensure_vector_scope(persona_core_id=persona_core_id, agent_id=agent_id)
        text_hits = self.repo.search_text(
            query=query,
            persona_core_id=persona_core_id,
            agent_id=agent_id,
            limit=resolved_limit,
        )
        vector_hits = self.vector_index.search(query=query, persona_core_id=persona_core_id, agent_id=agent_id)

        merged: Dict[str, tuple[MemoryHit, float]] = {}
        for item in text_hits:
            hit = MemoryHit.model_validate(item)
            merged[item.id] = (hit, self._score_hit(hit, terms))

        if vector_hits:
            items_by_id = self.repo.get_by_ids(
                [str(hit["memory_id"]) for hit in vector_hits[:resolved_limit]],
                persona_core_id=persona_core_id,
                agent_id=agent_id,
            )
            for vector_hit in vector_hits[:resolved_limit]:
                item = items_by_id.get(str(vector_hit["memory_id"]))
                if item is not None:
                    hit = MemoryHit.model_validate(item)
                    existing_score = merged.get(item.id, (hit, 0.0))[1]
                    vector_score = float(vector_hit.get("score", 0.0))
                    merged[item.id] = (hit, max(existing_score, vector_score))

        ranked = sorted(
            merged.values(),
            key=lambda entry: (entry[1], entry[0].importance, entry[0].confidence),
            reverse=True,
        )
        return [hit for hit, _score in ranked[:resolved_limit]]

    def search_context(
        self,
        *,
        query: str,
        persona_core_id: str,
        agent_id: Optional[str],
        limit: Optional[int] = None,
        evidence_limit_per_memory: Optional[int] = None,
    ) -> List[Dict[str, object]]:
        hits = self.search(
            query=query,
            persona_core_id=persona_core_id,
            agent_id=agent_id,
            limit=limit,
        )
        evidence_map = self.repo.list_evidences_for_memory_ids(
            [hit.id for hit in hits],
            limit_per_memory=evidence_limit_per_memory or self.evidence_limit_per_memory,
        )
        return [
            {
                **hit.model_dump(),
                "evidences": [
                    {
                        "label": evidence.label,
                        "excerpt": evidence.excerpt,
                        "evidence_type": evidence.evidence_type,
                        "created_at": evidence.created_at,
                    }
                    for evidence in evidence_map.get(hit.id, [])
                ],
            }
            for hit in hits
        ]

    def _score_hit(self, hit: MemoryHit, terms: List[str]) -> float:
        summary = hit.summary.lower()
        lexical_score = sum(1 for term in terms if term in summary)
        return lexical_score + hit.importance + hit.confidence * 0.1

    def _ensure_vector_scope(self, *, persona_core_id: str, agent_id: Optional[str]) -> None:
        has_scope = getattr(self.vector_index, "has_scope", None)
        if callable(has_scope) and has_scope(persona_core_id=persona_core_id, agent_id=agent_id):
            return

        for item in self.repo.list_for_persona(persona_core_id=persona_core_id, agent_id=agent_id):
            self._upsert_vector_for_item(item)

    def _upsert_vector_for_item(self, item) -> None:
        embedding_model = getattr(self.vector_index, "embedding_model", self.vector_index.__class__.__name__)
        summary_hash = hash_memory_summary(item.summary)
        cached_vector = self.repo.get_memory_embedding(
            memory_id=item.id,
            embedding_model=embedding_model,
            summary_hash=summary_hash,
        )
        vector = self.vector_index.upsert(
            memory_id=item.id,
            summary=item.summary,
            persona_core_id=item.persona_core_id,
            agent_id=item.agent_id,
            importance=item.importance,
            vector=cached_vector,
        )
        if cached_vector is None and vector is not None:
            self.repo.upsert_memory_embedding(
                memory_id=item.id,
                embedding_model=embedding_model,
                summary_hash=summary_hash,
                vector=vector,
            )
