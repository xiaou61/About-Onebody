from __future__ import annotations

import re
from typing import List, Optional

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from backend.app.models.memory_evidence import MemoryEvidence
from backend.app.models.memory_item import MemoryItem
from backend.app.models.memory_revision import MemoryRevision


def tokenize_query(query: str) -> List[str]:
    ascii_terms = re.findall(r"[A-Za-z0-9_]+", query)
    cjk_terms = [char for char in query if "\u4e00" <= char <= "\u9fff"]
    return ascii_terms + cjk_terms


class MemoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, memory_id: str) -> Optional[MemoryItem]:
        return self.db.get(MemoryItem, memory_id)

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

    def list_for_persona(self, *, persona_core_id: str, agent_id: Optional[str]) -> List[MemoryItem]:
        stmt: Select[tuple[MemoryItem]] = (
            select(MemoryItem)
            .where(MemoryItem.persona_core_id == persona_core_id)
            .where(or_(MemoryItem.agent_id.is_(None), MemoryItem.agent_id == agent_id))
        )
        return list(self.db.scalars(stmt))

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

        rows = list(self.db.scalars(stmt))
        if not query:
            return rows

        tokens = tokenize_query(query)
        if not tokens:
            return rows

        matched = []
        for row in rows:
            if any(token in row.summary for token in tokens):
                matched.append(row)
        return matched

    def search_text(self, *, query: str, persona_core_id: str, agent_id: Optional[str]) -> List[MemoryItem]:
        tokens = tokenize_query(query)
        stmt: Select[tuple[MemoryItem]] = (
            select(MemoryItem)
            .where(MemoryItem.persona_core_id == persona_core_id)
            .where(or_(MemoryItem.agent_id.is_(None), MemoryItem.agent_id == agent_id))
        )

        rows = list(self.db.scalars(stmt))
        if not tokens:
            return rows

        matched = []
        for row in rows:
            if any(token in row.summary for token in tokens):
                matched.append(row)
        return matched
