from typing import Any, Dict, List


class ProfileSnapshotBuilder:
    def build(self, recent_turns: List[dict], durable_memories: List[dict]) -> Dict[str, Any]:
        joined = " ".join(turn.get("content", "") for turn in recent_turns)
        summary = "最近对话较少"
        if "陪" in joined:
            summary = "最近互动更偏陪伴与安慰"
        elif "海边" in joined:
            summary = "最近话题围绕海边与回忆"

        return {
            "summary": summary,
            "memory_count": len(durable_memories),
        }
