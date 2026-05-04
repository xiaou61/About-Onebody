from __future__ import annotations

from dataclasses import dataclass
import logging
import re
from typing import Any

from backend.app.repositories.memory_repository import tokenize_query


logger = logging.getLogger(__name__)


MAX_KEYWORDS = 16
MAX_EXPANDED_QUERIES = 3


@dataclass(frozen=True)
class RetrievalQueryPlan:
    original_query: str
    semantic_query: str
    keywords: list[str]
    expanded_queries: list[str]
    source: str = "local"

    def as_search_text(self) -> str:
        parts = [self.semantic_query, *self.expanded_queries, *self.keywords, self.original_query]
        compact_parts = []
        seen = set()
        for part in parts:
            normalized = " ".join(part.strip().split())
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            compact_parts.append(normalized)
        return " ".join(compact_parts)

    def model_dump(self) -> dict[str, object]:
        return {
            "original_query": self.original_query,
            "semantic_query": self.semantic_query,
            "keywords": self.keywords,
            "expanded_queries": self.expanded_queries,
            "source": self.source,
        }


class RetrievalQueryPlanner:
    def __init__(self, model_client: Any = None) -> None:
        self.model_client = model_client

    def plan(self, query: str, *, persona_summary: str | None = None) -> RetrievalQueryPlan:
        normalized_query = " ".join(query.strip().split())
        if not normalized_query:
            return RetrievalQueryPlan(
                original_query="",
                semantic_query="",
                keywords=[],
                expanded_queries=[],
            )

        if self.model_client is not None:
            try:
                return self._from_model(
                    query=normalized_query,
                    payload=self.model_client.plan_query(
                        query=normalized_query,
                        persona_summary=persona_summary,
                    ),
                )
            except Exception:
                logger.exception("Model retrieval query planning failed; falling back to local planning.")

        return self._local_plan(normalized_query)

    def _from_model(self, *, query: str, payload: dict[str, Any]) -> RetrievalQueryPlan:
        semantic_query = self._coerce_text(payload.get("semantic_query")) or query
        keywords = self._coerce_list(payload.get("keywords"), max_items=MAX_KEYWORDS)
        expanded_queries = self._coerce_list(payload.get("expanded_queries"), max_items=MAX_EXPANDED_QUERIES)
        if not keywords:
            keywords = self._local_keywords(query)
        return RetrievalQueryPlan(
            original_query=query,
            semantic_query=semantic_query,
            keywords=keywords,
            expanded_queries=expanded_queries,
            source="model",
        )

    def _local_plan(self, query: str) -> RetrievalQueryPlan:
        keywords = self._local_keywords(query)
        return RetrievalQueryPlan(
            original_query=query,
            semantic_query=query,
            keywords=keywords,
            expanded_queries=[],
            source="local",
        )

    def _local_keywords(self, query: str) -> list[str]:
        ascii_terms = re.findall(r"[A-Za-z0-9_]+", query)
        cjk_chars = [term for term in tokenize_query(query) if len(term) == 1]
        terms = ascii_terms
        terms.extend(re.findall(r"[\u4e00-\u9fff]{2,8}", query))
        terms.extend(self._cjk_ngrams(query, size=2))
        terms.extend(self._cjk_ngrams(query, size=3))
        terms.extend(cjk_chars)
        return self._unique_terms(terms, max_items=MAX_KEYWORDS)

    def _cjk_ngrams(self, text: str, *, size: int) -> list[str]:
        compact = "".join(char for char in text if "\u4e00" <= char <= "\u9fff")
        if len(compact) < size:
            return []
        return [compact[index : index + size] for index in range(0, len(compact) - size + 1)]

    def _coerce_list(self, value: Any, *, max_items: int) -> list[str]:
        if not isinstance(value, list):
            return []
        return self._unique_terms(
            [self._coerce_text(item) for item in value],
            max_items=max_items,
        )

    def _unique_terms(self, terms: list[str | None], *, max_items: int) -> list[str]:
        seen = set()
        result = []
        for term in terms:
            normalized = self._coerce_text(term)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            result.append(normalized)
            if len(result) >= max_items:
                break
        return result

    def _coerce_text(self, value: Any) -> str | None:
        if not isinstance(value, str):
            return None
        normalized = " ".join(value.strip().split())
        return normalized or None
