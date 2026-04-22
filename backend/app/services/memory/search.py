from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.schemas.memory import MemoryCreate, MemoryHit
from backend.app.services.vector.qdrant_client import QdrantMemoryIndex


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
    def __init__(self, repo: MemoryRepository, vector_index: Optional[QdrantMemoryIndex] = None) -> None:
        self.repo = repo
        self.vector_index = vector_index or QdrantMemoryIndex()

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

        item = self.repo.create(**payload.model_dump(), evidence_refs=normalized_evidences)
        self.vector_index.upsert(
            memory_id=item.id,
            summary=item.summary,
            persona_core_id=item.persona_core_id,
            agent_id=item.agent_id,
            importance=item.importance,
        )
        return MemoryHit.model_validate(item)

    def search(self, *, query: str, persona_core_id: str, agent_id: Optional[str]) -> List[MemoryHit]:
        text_hits = self.repo.search_text(query=query, persona_core_id=persona_core_id, agent_id=agent_id)
        vector_hits = self.vector_index.search(query=query, persona_core_id=persona_core_id, agent_id=agent_id)

        merged: Dict[str, MemoryHit] = {}
        for item in text_hits:
            merged[item.id] = MemoryHit.model_validate(item)

        if vector_hits:
            all_items = {item.id: item for item in self.repo.list_for_persona(persona_core_id=persona_core_id, agent_id=agent_id)}
            for hit in vector_hits:
                item = all_items.get(hit["memory_id"])
                if item is not None:
                    merged[item.id] = MemoryHit.model_validate(item)

        return sorted(merged.values(), key=lambda entry: entry.importance, reverse=True)
