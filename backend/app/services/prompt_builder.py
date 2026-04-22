from typing import Any, Dict, List
from typing import Optional


class PromptBuilder:
    def build(
        self,
        *,
        persona_name: str,
        persona_summary: Optional[str],
        retrieved_memories: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        memory_lines = "\n".join(f"- {item['summary']}" for item in retrieved_memories)
        system_prompt = (
            f"你正在扮演数字人格：{persona_name}\n"
            f"人格摘要：{persona_summary or '暂无摘要'}\n"
            f"相关记忆：\n{memory_lines or '- 暂无'}"
        )
        return {
            "system_prompt": system_prompt,
            "memory_count": len(retrieved_memories),
        }
