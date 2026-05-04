from typing import Any, Dict, List
from typing import Optional


class PromptBuilder:
    def build(
        self,
        *,
        persona_name: str,
        persona_summary: Optional[str],
        retrieved_memories: List[Dict[str, Any]],
        source_chunks: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        memory_lines = "\n".join(self._format_memory_line(item) for item in retrieved_memories)
        source_chunk_lines = "\n".join(self._format_source_chunk_line(item) for item in source_chunks or [])
        system_prompt = (
            f"你正在扮演数字人格：{persona_name}\n"
            f"人格摘要：{persona_summary or '暂无摘要'}\n"
            "回答时优先使用有证据片段支撑的记忆；证据不足时保持克制，不要编造。\n"
            f"相关记忆：\n{memory_lines or '- 暂无'}\n"
            f"原始资料片段：\n{source_chunk_lines or '- 暂无'}"
        )
        return {
            "system_prompt": system_prompt,
            "memory_count": len(retrieved_memories),
            "source_chunk_count": len(source_chunks or []),
        }

    def _format_memory_line(self, item: Dict[str, Any]) -> str:
        memory_type = item.get("memory_type", "memory")
        summary = item.get("summary", "")
        importance = item.get("importance")
        confidence = item.get("confidence")
        score_bits = []
        if isinstance(importance, (int, float)):
            score_bits.append(f"importance={importance:.2f}")
        if isinstance(confidence, (int, float)):
            score_bits.append(f"confidence={confidence:.2f}")
        score_suffix = f" ({', '.join(score_bits)})" if score_bits else ""

        evidences = item.get("evidences")
        if not isinstance(evidences, list) or not evidences:
            return f"- [{memory_type}] {summary}{score_suffix}"

        evidence_lines = []
        for evidence in evidences[:2]:
            if not isinstance(evidence, dict):
                continue
            excerpt = str(evidence.get("excerpt") or "").strip()
            label = str(evidence.get("label") or "来源片段").strip()
            if excerpt:
                evidence_lines.append(f"  evidence: {label} -> {excerpt}")

        if not evidence_lines:
            return f"- [{memory_type}] {summary}{score_suffix}"

        return "\n".join([f"- [{memory_type}] {summary}{score_suffix}", *evidence_lines])

    def _format_source_chunk_line(self, item: Dict[str, Any]) -> str:
        source_name = str(item.get("source_name") or "导入资料").strip()
        speaker = str(item.get("speaker") or "unknown").strip()
        content_text = str(item.get("content_text") or "").strip()
        raw_timestamp = item.get("raw_timestamp")
        timestamp_prefix = f"{raw_timestamp} · " if raw_timestamp else ""
        return f"- {source_name} · {timestamp_prefix}{speaker}: {content_text}"
