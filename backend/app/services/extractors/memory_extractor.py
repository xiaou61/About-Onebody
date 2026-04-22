from typing import Any, Dict, List


class MemoryExtractor:
    def extract_facts(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        facts: List[Dict[str, Any]] = []
        for event in events:
            text = event.get("content_text", "")
            speaker = event.get("speaker", "unknown")
            happened_at = event.get("happened_at")
            source_name = event.get("metadata", {}).get("raw", {}).get("source_name")

            if "喜欢海边" in text:
                facts.append(
                    {
                        "subject": speaker,
                        "predicate": "likes",
                        "object": "海边",
                        "valid_from": happened_at,
                        "confidence": 0.9,
                        "excerpt": text,
                        "source_name": source_name,
                    }
                )

            if "不喜欢" in text:
                disliked = text.split("不喜欢", 1)[-1].strip() or "未知对象"
                facts.append(
                    {
                        "subject": speaker,
                        "predicate": "dislikes",
                        "object": disliked,
                        "valid_from": happened_at,
                        "confidence": 0.7,
                        "excerpt": text,
                        "source_name": source_name,
                    }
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
        return traits
