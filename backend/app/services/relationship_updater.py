from typing import Dict, List


class RelationshipUpdater:
    def update(self, recent_turns: List[dict]) -> Dict[str, float]:
        trust = 0.0
        intimacy = 0.0

        for turn in recent_turns:
            content = turn.get("content", "")
            if "谢谢" in content:
                trust += 0.1
            if "陪" in content:
                intimacy += 0.05
            if "一直" in content:
                trust += 0.05

        return {
            "trust": round(trust, 2),
            "intimacy": round(intimacy, 2),
        }
