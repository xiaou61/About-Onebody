from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.app.repositories.memory_repository import tokenize_query


class QdrantMemoryIndex:
    """Local fallback that mimics a tiny subset of Qdrant behavior.

    This keeps the service boundary stable while we are still in a local-only
    environment. Once the real Qdrant client is introduced, callers should not
    need to change.
    """

    def __init__(self) -> None:
        self._items: Dict[str, Dict[str, Any]] = {}

    def upsert(
        self,
        *,
        memory_id: str,
        summary: str,
        persona_core_id: str,
        agent_id: Optional[str],
        importance: float,
    ) -> None:
        self._items[memory_id] = {
            "memory_id": memory_id,
            "summary": summary,
            "persona_core_id": persona_core_id,
            "agent_id": agent_id,
            "importance": importance,
        }

    def search(self, *, query: str, persona_core_id: str, agent_id: Optional[str]) -> List[Dict[str, Any]]:
        terms = tokenize_query(query)
        results: List[Dict[str, Any]] = []

        for item in self._items.values():
            if item["persona_core_id"] != persona_core_id:
                continue
            if item["agent_id"] not in (None, agent_id):
                continue

            score = 0
            for term in terms:
                if term in item["summary"]:
                    score += 1

            if score > 0:
                results.append({**item, "score": score + item["importance"]})

        return sorted(results, key=lambda entry: entry["score"], reverse=True)
