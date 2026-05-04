from __future__ import annotations

import hashlib
import json
import re
from typing import List, Optional, Sequence

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from backend.app.models.memory_evidence import MemoryEvidence
from backend.app.models.memory_embedding import MemoryEmbedding
from backend.app.models.memory_item import MemoryItem
from backend.app.models.memory_revision import MemoryRevision
from backend.app.models.import_source_chunk import ImportSourceChunk
from backend.app.models.import_source_chunk_embedding import ImportSourceChunkEmbedding


def tokenize_query(query: str) -> List[str]:
    ascii_terms = [term.lower() for term in re.findall(r"[A-Za-z0-9_]+", query)]
    cjk_terms = [char for char in query if "\u4e00" <= char <= "\u9fff"]
    tokens = []
    seen = set()
    for token in ascii_terms + cjk_terms:
        if token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens


def build_summary_match(tokens: Sequence[str]):
    return or_(*(func.lower(MemoryItem.summary).contains(token, autoescape=True) for token in tokens))


def build_source_chunk_match(tokens: Sequence[str]):
    return or_(*(func.lower(ImportSourceChunk.content_text).contains(token, autoescape=True) for token in tokens))


def normalize_memory_summary(summary: str) -> str:
    return " ".join(summary.strip().split()).lower()


def hash_memory_summary(summary: str) -> str:
    return hashlib.sha256(normalize_memory_summary(summary).encode("utf-8")).hexdigest()


class MemoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, memory_id: str) -> Optional[MemoryItem]:
        return self.db.get(MemoryItem, memory_id)

    def get_memory_embedding(
        self,
        *,
        memory_id: str,
        embedding_model: str,
        summary_hash: str,
    ) -> Optional[list[float]]:
        stmt = (
            select(MemoryEmbedding)
            .where(MemoryEmbedding.memory_id == memory_id)
            .where(MemoryEmbedding.embedding_model == embedding_model)
            .where(MemoryEmbedding.summary_hash == summary_hash)
            .limit(1)
        )
        row = self.db.scalars(stmt).first()
        if row is None:
            return None
        return list(json.loads(row.vector_json))

    def upsert_memory_embedding(
        self,
        *,
        memory_id: str,
        embedding_model: str,
        summary_hash: str,
        vector: list[float],
    ) -> MemoryEmbedding:
        stmt = (
            select(MemoryEmbedding)
            .where(MemoryEmbedding.memory_id == memory_id)
            .where(MemoryEmbedding.embedding_model == embedding_model)
            .limit(1)
        )
        row = self.db.scalars(stmt).first()
        if row is None:
            row = MemoryEmbedding(
                memory_id=memory_id,
                embedding_model=embedding_model,
                summary_hash=summary_hash,
                dimensions=len(vector),
                vector_json=json.dumps(vector),
            )
        else:
            row.summary_hash = summary_hash
            row.dimensions = len(vector)
            row.vector_json = json.dumps(vector)

        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_source_chunk_embedding(
        self,
        *,
        source_chunk_id: str,
        embedding_model: str,
        content_hash: str,
    ) -> Optional[list[float]]:
        stmt = (
            select(ImportSourceChunkEmbedding)
            .where(ImportSourceChunkEmbedding.source_chunk_id == source_chunk_id)
            .where(ImportSourceChunkEmbedding.embedding_model == embedding_model)
            .where(ImportSourceChunkEmbedding.content_hash == content_hash)
            .limit(1)
        )
        row = self.db.scalars(stmt).first()
        if row is None:
            return None
        return list(json.loads(row.vector_json))

    def upsert_source_chunk_embedding(
        self,
        *,
        source_chunk_id: str,
        embedding_model: str,
        content_hash: str,
        vector: list[float],
    ) -> ImportSourceChunkEmbedding:
        stmt = (
            select(ImportSourceChunkEmbedding)
            .where(ImportSourceChunkEmbedding.source_chunk_id == source_chunk_id)
            .where(ImportSourceChunkEmbedding.embedding_model == embedding_model)
            .limit(1)
        )
        row = self.db.scalars(stmt).first()
        if row is None:
            row = ImportSourceChunkEmbedding(
                source_chunk_id=source_chunk_id,
                embedding_model=embedding_model,
                content_hash=content_hash,
                dimensions=len(vector),
                vector_json=json.dumps(vector),
            )
        else:
            row.content_hash = content_hash
            row.dimensions = len(vector)
            row.vector_json = json.dumps(vector)

        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_by_ids(
        self,
        memory_ids: Sequence[str],
        *,
        persona_core_id: str,
        agent_id: Optional[str],
    ) -> dict[str, MemoryItem]:
        if not memory_ids:
            return {}

        stmt = (
            self._persona_scope_stmt(persona_core_id=persona_core_id, agent_id=agent_id)
            .where(MemoryItem.id.in_(list(memory_ids)))
        )
        return {item.id: item for item in self.db.scalars(stmt)}

    def create(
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
        happened_at=None,
        valid_from=None,
        valid_to=None,
        evidence_refs: Optional[List[dict]] = None,
    ) -> MemoryItem:
        item = MemoryItem(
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
        self.db.add(item)
        self.db.flush()

        for ref in evidence_refs or []:
            evidence = MemoryEvidence(
                memory_id=item.id,
                evidence_type=ref.get("evidence_type", "note"),
                source_id=ref.get("source_id"),
                label=ref.get("label", "来源片段"),
                excerpt=ref.get("excerpt", ""),
                created_at=ref.get("created_at") or item.created_at,
            )
            self.db.add(evidence)

        self.db.commit()
        self.db.refresh(item)
        return item

    def create_or_merge(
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
        happened_at=None,
        valid_from=None,
        valid_to=None,
        evidence_refs: Optional[List[dict]] = None,
    ) -> MemoryItem:
        existing = self.find_equivalent_memory(
            persona_core_id=persona_core_id,
            agent_id=agent_id,
            memory_type=memory_type,
            summary=summary,
        )
        if existing is None:
            return self.create(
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
                evidence_refs=evidence_refs,
            )

        next_importance = max(existing.importance, importance)
        next_confidence = max(existing.confidence, confidence)
        has_score_changes = next_importance != existing.importance or next_confidence != existing.confidence

        if has_score_changes:
            self.db.add(
                MemoryRevision(
                    memory_id=existing.id,
                    editor="system_merge",
                    before_summary=existing.summary,
                    after_summary=existing.summary,
                    before_importance=existing.importance,
                    after_importance=next_importance,
                    before_confidence=existing.confidence,
                    after_confidence=next_confidence,
                    before_status=existing.status,
                    after_status=existing.status,
                )
            )
            existing.importance = next_importance
            existing.confidence = next_confidence

        existing.happened_at = existing.happened_at or happened_at
        existing.valid_from = self._min_optional_datetime(existing.valid_from, valid_from)
        existing.valid_to = self._max_optional_datetime(existing.valid_to, valid_to)

        self._append_unique_evidences(existing, evidence_refs or [])
        self.db.add(existing)
        self.db.commit()
        self.db.refresh(existing)
        return existing

    def find_equivalent_memory(
        self,
        *,
        persona_core_id: str,
        agent_id: Optional[str],
        memory_type: str,
        summary: str,
    ) -> Optional[MemoryItem]:
        normalized_summary = normalize_memory_summary(summary)
        stmt = (
            select(MemoryItem)
            .where(MemoryItem.persona_core_id == persona_core_id)
            .where(self._exact_agent_scope_filter(agent_id))
            .where(MemoryItem.memory_type == memory_type)
            .where(func.lower(func.trim(MemoryItem.summary)) == normalized_summary)
            .limit(1)
        )
        return self.db.scalars(stmt).first()

    def _append_unique_evidences(self, item: MemoryItem, evidence_refs: List[dict]) -> None:
        if not evidence_refs:
            return

        existing_signatures = set(
            self.db.execute(
                select(MemoryEvidence.evidence_type, MemoryEvidence.source_id, MemoryEvidence.excerpt)
                .where(MemoryEvidence.memory_id == item.id)
            ).all()
        )
        for ref in evidence_refs:
            evidence_type = ref.get("evidence_type", "note")
            source_id = ref.get("source_id")
            excerpt = ref.get("excerpt", "")
            signature = (evidence_type, source_id, excerpt)
            if signature in existing_signatures:
                continue

            existing_signatures.add(signature)
            self.db.add(
                MemoryEvidence(
                    memory_id=item.id,
                    evidence_type=evidence_type,
                    source_id=source_id,
                    label=ref.get("label", "来源片段"),
                    excerpt=excerpt,
                    created_at=ref.get("created_at") or item.created_at,
                )
            )

    def _min_optional_datetime(self, current, candidate):
        if current is None:
            return candidate
        if candidate is None:
            return current
        return min(current, candidate)

    def _max_optional_datetime(self, current, candidate):
        if current is None:
            return candidate
        if candidate is None:
            return current
        return max(current, candidate)

    def update(
        self,
        item: MemoryItem,
        *,
        summary: Optional[str] = None,
        importance: Optional[float] = None,
        confidence: Optional[float] = None,
        status: Optional[str] = None,
    ) -> MemoryItem:
        next_summary = item.summary if summary is None else summary
        next_importance = item.importance if importance is None else importance
        next_confidence = item.confidence if confidence is None else confidence
        next_status = item.status if status is None else status

        has_changes = any(
            [
                next_summary != item.summary,
                next_importance != item.importance,
                next_confidence != item.confidence,
                next_status != item.status,
            ]
        )

        if has_changes:
            revision = MemoryRevision(
                memory_id=item.id,
                before_summary=item.summary,
                after_summary=next_summary,
                before_importance=item.importance,
                after_importance=next_importance,
                before_confidence=item.confidence,
                after_confidence=next_confidence,
                before_status=item.status,
                after_status=next_status,
            )
            self.db.add(revision)

        item.summary = next_summary
        item.importance = next_importance
        item.confidence = next_confidence
        item.status = next_status

        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def list_revisions(self, *, memory_id: str) -> List[MemoryRevision]:
        stmt: Select[tuple[MemoryRevision]] = (
            select(MemoryRevision)
            .where(MemoryRevision.memory_id == memory_id)
            .order_by(MemoryRevision.created_at.desc())
        )
        return list(self.db.scalars(stmt))

    def list_evidences(self, *, memory_id: str) -> List[MemoryEvidence]:
        stmt: Select[tuple[MemoryEvidence]] = (
            select(MemoryEvidence)
            .where(MemoryEvidence.memory_id == memory_id)
            .order_by(MemoryEvidence.created_at.asc())
        )
        return list(self.db.scalars(stmt))

    def list_evidences_for_memory_ids(
        self,
        memory_ids: Sequence[str],
        *,
        limit_per_memory: int = 2,
    ) -> dict[str, list[MemoryEvidence]]:
        if not memory_ids:
            return {}

        stmt: Select[tuple[MemoryEvidence]] = (
            select(MemoryEvidence)
            .where(MemoryEvidence.memory_id.in_(list(memory_ids)))
            .order_by(MemoryEvidence.memory_id.asc(), MemoryEvidence.created_at.desc())
        )
        grouped: dict[str, list[MemoryEvidence]] = {memory_id: [] for memory_id in memory_ids}
        for evidence in self.db.scalars(stmt):
            bucket = grouped.setdefault(evidence.memory_id, [])
            if len(bucket) < limit_per_memory:
                bucket.append(evidence)
        return grouped

    def list_source_chunks_for_persona(
        self,
        *,
        subject_id: str,
        limit: int = 200,
    ) -> List[ImportSourceChunk]:
        stmt = (
            select(ImportSourceChunk)
            .where(ImportSourceChunk.subject_id == subject_id)
            .order_by(ImportSourceChunk.created_at.desc(), ImportSourceChunk.chunk_index.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def get_source_chunks_by_ids(
        self,
        source_chunk_ids: Sequence[str],
        *,
        subject_id: str,
    ) -> dict[str, ImportSourceChunk]:
        if not source_chunk_ids:
            return {}

        stmt = (
            select(ImportSourceChunk)
            .where(ImportSourceChunk.subject_id == subject_id)
            .where(ImportSourceChunk.id.in_(list(source_chunk_ids)))
        )
        return {chunk.id: chunk for chunk in self.db.scalars(stmt)}

    def list_source_chunks_for_import_job(self, *, import_job_id: str) -> List[ImportSourceChunk]:
        stmt = (
            select(ImportSourceChunk)
            .where(ImportSourceChunk.import_job_id == import_job_id)
            .order_by(ImportSourceChunk.chunk_index.asc())
        )
        return list(self.db.scalars(stmt))

    def search_source_chunks_text(
        self,
        *,
        query: str,
        subject_id: str,
        limit: int,
    ) -> List[ImportSourceChunk]:
        tokens = tokenize_query(query)
        if not tokens:
            return self.list_source_chunks_for_persona(subject_id=subject_id, limit=limit)

        stmt = (
            select(ImportSourceChunk)
            .where(ImportSourceChunk.subject_id == subject_id)
            .where(build_source_chunk_match(tokens))
            .order_by(ImportSourceChunk.created_at.desc(), ImportSourceChunk.chunk_index.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def list_for_persona(self, *, persona_core_id: str, agent_id: Optional[str]) -> List[MemoryItem]:
        stmt = self._persona_scope_stmt(persona_core_id=persona_core_id, agent_id=agent_id)
        return list(self.db.scalars(stmt))

    def list_top_for_persona(
        self,
        *,
        persona_core_id: str,
        agent_id: Optional[str],
        limit: int,
    ) -> List[MemoryItem]:
        stmt = (
            self._persona_scope_stmt(persona_core_id=persona_core_id, agent_id=agent_id)
            .order_by(MemoryItem.importance.desc(), MemoryItem.confidence.desc(), MemoryItem.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def count_for_persona(self, *, persona_core_id: str, agent_id: Optional[str]) -> int:
        stmt = (
            select(func.count())
            .select_from(MemoryItem)
            .where(MemoryItem.persona_core_id == persona_core_id)
            .where(self._agent_scope_filter(agent_id))
        )
        return int(self.db.scalar(stmt) or 0)

    def _persona_scope_stmt(self, *, persona_core_id: str, agent_id: Optional[str]) -> Select[tuple[MemoryItem]]:
        stmt: Select[tuple[MemoryItem]] = (
            select(MemoryItem)
            .where(MemoryItem.persona_core_id == persona_core_id)
            .where(self._agent_scope_filter(agent_id))
        )
        return stmt

    def _agent_scope_filter(self, agent_id: Optional[str]):
        if agent_id is None:
            return MemoryItem.agent_id.is_(None)
        return or_(MemoryItem.agent_id.is_(None), MemoryItem.agent_id == agent_id)

    def _exact_agent_scope_filter(self, agent_id: Optional[str]):
        if agent_id is None:
            return MemoryItem.agent_id.is_(None)
        return MemoryItem.agent_id == agent_id

    def list_catalog(
        self,
        *,
        persona_core_id: Optional[str] = None,
        agent_id: Optional[str] = None,
        memory_type: Optional[str] = None,
        query: Optional[str] = None,
    ) -> List[MemoryItem]:
        stmt: Select[tuple[MemoryItem]] = select(MemoryItem)

        if persona_core_id is not None:
            stmt = stmt.where(MemoryItem.persona_core_id == persona_core_id)

        if agent_id is not None:
            stmt = stmt.where(or_(MemoryItem.agent_id.is_(None), MemoryItem.agent_id == agent_id))

        if memory_type is not None:
            stmt = stmt.where(MemoryItem.memory_type == memory_type)

        if not query:
            return list(self.db.scalars(stmt))

        tokens = tokenize_query(query)
        if not tokens:
            return list(self.db.scalars(stmt))

        stmt = stmt.where(build_summary_match(tokens))
        return list(self.db.scalars(stmt))

    def search_text(
        self,
        *,
        query: str,
        persona_core_id: str,
        agent_id: Optional[str],
        limit: Optional[int] = None,
    ) -> List[MemoryItem]:
        tokens = tokenize_query(query)
        stmt = self._persona_scope_stmt(persona_core_id=persona_core_id, agent_id=agent_id)
        if not tokens:
            stmt = stmt.order_by(MemoryItem.importance.desc(), MemoryItem.confidence.desc(), MemoryItem.created_at.desc())
            if limit is not None:
                stmt = stmt.limit(limit)
            return list(self.db.scalars(stmt))

        stmt = (
            stmt.where(build_summary_match(tokens))
            .order_by(MemoryItem.importance.desc(), MemoryItem.confidence.desc(), MemoryItem.created_at.desc())
        )
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt))
