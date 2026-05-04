import re
import logging
from typing import Any, Dict, List, Optional


LIKE_OBJECT_PATTERN = re.compile(r"(?<!不)(?:最|很|也)?喜欢(?P<object>[^，。！？\n\r]{1,24})")
DISLIKE_OBJECT_PATTERN = re.compile(r"不喜欢(?P<object>[^，。！？\n\r]{1,24})")
HABIT_OBJECT_PATTERN = re.compile(r"(?:也)?会(?P<object>[^，。！？\n\r]{2,32})")
TARGET_REFERENCE_PATTERN = re.compile(r"(你|妳|她|ta|TA|对方)")
logger = logging.getLogger(__name__)


def normalize_preference_object(value: str) -> str:
    normalized = " ".join(value.strip().split())
    return normalized.strip("，。！？,.!?:：;；") or "未知对象"


class MemoryExtractor:
    def __init__(self, model_client: Any = None) -> None:
        self.model_client = model_client

    def extract_facts(
        self,
        events: List[Dict[str, Any]],
        *,
        subject_name: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        facts: List[Dict[str, Any]] = []
        seen_fact_keys = set()

        def resolve_subject(text: str, speaker: str) -> str:
            normalized_subject = (subject_name or "").strip()
            if normalized_subject and TARGET_REFERENCE_PATTERN.search(text):
                return normalized_subject
            return speaker

        def append_fact(
            *,
            speaker: str,
            predicate: str,
            obj: str,
            happened_at: Any,
            confidence: float,
            text: str,
            source_name: Any,
        ) -> None:
            normalized_obj = normalize_preference_object(obj)
            key = (speaker, predicate, normalized_obj, happened_at)
            if key in seen_fact_keys:
                return
            seen_fact_keys.add(key)
            facts.append(
                {
                    "subject": speaker,
                    "predicate": predicate,
                    "object": normalized_obj,
                    "valid_from": happened_at,
                    "confidence": confidence,
                    "excerpt": text,
                    "source_name": source_name,
                }
            )

        if self.model_client is not None:
            try:
                for fact in self.model_client.extract_facts(events, subject_name=subject_name):
                    append_fact(
                        speaker=str(fact.get("subject") or subject_name or "她"),
                        predicate=str(fact.get("predicate") or "other"),
                        obj=str(fact.get("object") or "未知对象"),
                        happened_at=fact.get("happened_at") or None,
                        confidence=float(fact.get("confidence") or 0.6),
                        text=str(fact.get("excerpt") or ""),
                        source_name=fact.get("source_name") or None,
                    )
            except Exception:
                logger.exception("Model memory extraction failed; falling back to rule extraction.")

        for event in events:
            text = event.get("content_text", "")
            speaker = event.get("speaker", "unknown")
            subject = resolve_subject(text, speaker)
            happened_at = event.get("happened_at")
            source_name = event.get("metadata", {}).get("raw", {}).get("source_name")

            for match in LIKE_OBJECT_PATTERN.finditer(text):
                append_fact(
                    speaker=subject,
                    predicate="likes",
                    obj=match.group("object"),
                    happened_at=happened_at,
                    confidence=0.9,
                    text=text,
                    source_name=source_name,
                )

            for match in DISLIKE_OBJECT_PATTERN.finditer(text):
                append_fact(
                    speaker=subject,
                    predicate="dislikes",
                    obj=match.group("object"),
                    happened_at=happened_at,
                    confidence=0.7,
                    text=text,
                    source_name=source_name,
                )

            for match in HABIT_OBJECT_PATTERN.finditer(text):
                append_fact(
                    speaker=subject,
                    predicate="habit",
                    obj=match.group("object"),
                    happened_at=happened_at,
                    confidence=0.68,
                    text=text,
                    source_name=source_name,
                )
        return facts

    def extract_style_samples(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        samples: List[Dict[str, Any]] = []
        for event in events:
            text = event.get("content_text", "")
            source_name = event.get("metadata", {}).get("raw", {}).get("source_name")
            if text:
                samples.append(
                    {
                        "speaker": event.get("speaker", "unknown"),
                        "sample_text": text,
                        "happened_at": event.get("happened_at"),
                        "source_name": source_name,
                    }
                )
        return samples

    def extract_profile_traits(self, facts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        traits: List[Dict[str, Any]] = []
        for fact in facts:
            if fact.get("predicate") == "likes":
                traits.append(
                    {
                        "trait_type": "preference",
                        "summary": f"{fact['subject']}喜欢{fact['object']}",
                        "source_excerpt": fact.get("excerpt"),
                        "source_name": fact.get("source_name"),
                    }
                )
            if fact.get("predicate") == "habit":
                traits.append(
                    {
                        "trait_type": "habit",
                        "summary": f"{fact['subject']}会{fact['object']}",
                        "source_excerpt": fact.get("excerpt"),
                        "source_name": fact.get("source_name"),
                    }
                )
        return traits
