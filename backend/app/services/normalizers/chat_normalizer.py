from typing import Any, Dict, List


class ChatNormalizer:
    def normalize(self, payload: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized: List[Dict[str, Any]] = []
        for item in payload:
            normalized.append(
                {
                    "speaker": item.get("speaker", "unknown"),
                    "participants": [item.get("speaker", "unknown")],
                    "content_text": item.get("text", ""),
                    "happened_at": item.get("timestamp"),
                    "source_type": "chat",
                    "metadata": {"raw": item},
                }
            )
        return normalized
