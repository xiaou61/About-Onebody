from __future__ import annotations

from typing import Any, Dict, List, Set

from langgraph.runtime import Runtime

from backend.app.graphs.ingestion.state import IngestionRuntimeContext, IngestionState
from backend.app.services.extractors.memory_extractor import MemoryExtractor
from backend.app.services.normalizers.chat_normalizer import ChatNormalizer


chat_normalizer = ChatNormalizer()
memory_extractor = MemoryExtractor()
MAX_STYLE_SAMPLES = 8


def update_graph_meta(state: IngestionState, **changes: object) -> dict[str, object]:
    return {
        **state.get("graph_meta", {}),
        **changes,
    }


def build_subject_aliases(subject_name: str) -> Set[str]:
    aliases = {subject_name.strip().lower()} if subject_name and subject_name.strip() else set()
    aliases.update({"她", "ta", "对方"})
    return aliases


def is_subject_speaker(speaker: str, aliases: Set[str]) -> bool:
    if not aliases:
        return True
    return (speaker or "").strip().lower() in aliases


def truncate_text(value: str, limit: int = 220) -> str:
    normalized = " ".join((value or "").split())
    if len(normalized) <= limit:
        return normalized
    return "{}...".format(normalized[: limit - 3])


def build_fact_summary(fact: Dict[str, Any]) -> str:
    subject = fact.get("subject") or "她"
    predicate = fact.get("predicate")
    obj = fact.get("object") or "未知对象"

    if predicate == "likes":
        return f"{subject}喜欢{obj}"
    if predicate == "dislikes":
        return f"{subject}不喜欢{obj}"
    if predicate == "habit":
        return f"{subject}会{obj}"
    return f"{subject}与{obj}有关"


def build_evidence_refs(
    state: IngestionState,
    *,
    excerpt: str,
    speaker: str = "",
    created_at: Any = None,
    source_name: str = "",
) -> List[Dict[str, Any]]:
    resolved_source_name = source_name or state.get("source_name") or "导入资料"
    label = resolved_source_name
    if speaker:
        label = f"{resolved_source_name} · {speaker}"

    return [
        {
            "evidence_type": "import_file",
            "source_id": state.get("job_id"),
            "label": label,
            "excerpt": truncate_text(excerpt) or f"来自 {resolved_source_name} 的导入片段",
            "created_at": created_at,
        }
    ]


def register_import(state: IngestionState) -> IngestionState:
    return {
        "graph_meta": {
            "job_id": state.get("job_id"),
            "status": "registered",
            "stage_details": {
                "source_name": state.get("source_name"),
            },
        }
    }


def normalize_source(state: IngestionState) -> IngestionState:
    payload = state.get("source_payload", [])
    return {
        "normalized_events": chat_normalizer.normalize(payload),
        "graph_meta": update_graph_meta(
            state,
            status="normalized",
            stage_details={
                "normalized_events": len(payload),
            },
        ),
    }


def segment_episodes(state: IngestionState) -> IngestionState:
    events = state.get("normalized_events", [])
    return {
        "episodes": [
            {
                "episode_type": "chat_turn",
                "participants": event.get("participants", []),
                "summary": event.get("content_text", ""),
                "happened_at": event.get("happened_at"),
                "source_type": event.get("source_type", "chat"),
            }
            for event in events
        ],
        "graph_meta": update_graph_meta(
            state,
            status="segmented",
            stage_details={
                "episodes": len(events),
            },
        ),
    }


def extract_memories(state: IngestionState, runtime: Runtime[IngestionRuntimeContext]) -> IngestionState:
    events = state.get("normalized_events", [])
    extractor = runtime.context.get("memory_extractor") or memory_extractor
    facts = extractor.extract_facts(events, subject_name=state.get("subject_name"))
    style_samples = extractor.extract_style_samples(events)
    aliases = build_subject_aliases(state.get("subject_name", ""))

    matched_facts = [fact for fact in facts if is_subject_speaker(str(fact.get("subject", "")), aliases)]
    matched_samples = [
        sample for sample in style_samples if is_subject_speaker(str(sample.get("speaker", "")), aliases)
    ]

    selected_facts = matched_facts or facts
    selected_samples = matched_samples or style_samples

    deduped_samples = []
    seen_samples = set()
    for sample in selected_samples:
        sample_text = truncate_text(str(sample.get("sample_text", "")), 320)
        if not sample_text or sample_text in seen_samples:
            continue
        seen_samples.add(sample_text)
        deduped_samples.append(
            {
                **sample,
                "sample_text": sample_text,
            }
        )

    return {
        "facts": selected_facts,
        "style_samples": deduped_samples[:MAX_STYLE_SAMPLES],
        "profile_traits": extractor.extract_profile_traits(selected_facts),
        "graph_meta": update_graph_meta(
            state,
            status="extracted",
            stage_details={
                "facts": len(selected_facts),
                "style_samples": len(deduped_samples[:MAX_STYLE_SAMPLES]),
            },
        ),
    }


def merge_conflicts(state: IngestionState) -> IngestionState:
    seen = set()
    merged = []
    for fact in state.get("facts", []):
        key = (fact.get("subject"), fact.get("predicate"), fact.get("object"))
        if key in seen:
            continue
        seen.add(key)
        merged.append(fact)
    return {
        "facts": merged,
        "graph_meta": update_graph_meta(
            state,
            status="merged",
            stage_details={
                "facts": len(merged),
            },
        ),
    }


def persist_results(state: IngestionState, runtime: Runtime[IngestionRuntimeContext]) -> IngestionState:
    persisted_memories = []
    memory_service = runtime.context.get("memory_service")

    if memory_service is not None:
        for fact in state.get("facts", []):
            hit = memory_service.index(
                user_id=state["user_id"],
                subject_id=state["subject_id"],
                persona_core_id=state["persona_core_id"],
                agent_id=None,
                memory_type="fact",
                summary=build_fact_summary(fact),
                importance=0.82,
                confidence=fact.get("confidence", 0.78),
                happened_at=fact.get("valid_from"),
                valid_from=fact.get("valid_from"),
                evidence_refs=build_evidence_refs(
                    state,
                    excerpt=str(fact.get("excerpt", "")),
                    speaker=str(fact.get("subject", "")),
                    created_at=fact.get("valid_from"),
                    source_name=str(fact.get("source_name") or ""),
                ),
            )
            persisted_memories.append(hit.id)

        for trait in state.get("profile_traits", []):
            summary = truncate_text(str(trait.get("summary", "")), 200)
            if not summary:
                continue
            hit = memory_service.index(
                user_id=state["user_id"],
                subject_id=state["subject_id"],
                persona_core_id=state["persona_core_id"],
                agent_id=None,
                memory_type="profile_trait",
                summary=summary,
                importance=0.7,
                confidence=0.63,
                evidence_refs=build_evidence_refs(
                    state,
                    excerpt=str(trait.get("source_excerpt") or summary),
                    source_name=str(trait.get("source_name") or ""),
                ),
            )
            persisted_memories.append(hit.id)

        for sample in state.get("style_samples", []):
            sample_text = truncate_text(str(sample.get("sample_text", "")), 220)
            if not sample_text:
                continue
            speaker = str(sample.get("speaker") or state.get("subject_name") or "她")
            hit = memory_service.index(
                user_id=state["user_id"],
                subject_id=state["subject_id"],
                persona_core_id=state["persona_core_id"],
                agent_id=None,
                memory_type="style_sample",
                summary=truncate_text(f"{speaker}的表达样本：{sample_text}", 260),
                importance=0.54,
                confidence=0.74,
                happened_at=sample.get("happened_at"),
                evidence_refs=build_evidence_refs(
                    state,
                    excerpt=sample_text,
                    speaker=speaker,
                    created_at=sample.get("happened_at"),
                    source_name=str(sample.get("source_name") or ""),
                ),
            )
            persisted_memories.append(hit.id)

    return {
        "graph_meta": update_graph_meta(
            state,
            persisted_counts={
                "episodes": len(state.get("episodes", [])),
                "facts": len(state.get("facts", [])),
                "style_samples": len(state.get("style_samples", [])),
                "profile_traits": len(state.get("profile_traits", [])),
                "memory_items": len(persisted_memories),
            },
            persisted_memory_ids=persisted_memories,
            status="persisted",
            stage_details={
                "memory_items": len(persisted_memories),
                "facts": len(state.get("facts", [])),
                "style_samples": len(state.get("style_samples", [])),
            },
        )
    }


def refresh_persona_core(state: IngestionState) -> IngestionState:
    return {
        "graph_meta": update_graph_meta(
            state,
            persona_refresh_needed=bool(state.get("facts") or state.get("profile_traits")),
            status="completed",
            stage_details={
                "persona_refresh_needed": bool(state.get("facts") or state.get("profile_traits")),
            },
        )
    }
