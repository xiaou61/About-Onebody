from backend.app.services.prompt_builder import PromptBuilder


def test_prompt_builder_includes_memory_evidence_snippets() -> None:
    prompt = PromptBuilder().build(
        persona_name="关于她",
        persona_summary="安静、细腻",
        retrieved_memories=[
            {
                "memory_type": "fact",
                "summary": "她喜欢海边",
                "importance": 0.82,
                "confidence": 0.9,
                "evidences": [
                    {
                        "label": "chat.txt · 她",
                        "excerpt": "我最喜欢海边",
                    }
                ],
            }
        ],
        source_chunks=[
            {
                "source_name": "chat.txt",
                "speaker": "她",
                "content_text": "说慢一点也没关系",
            }
        ],
    )

    assert "不要编造" in prompt["system_prompt"]
    assert "[fact] 她喜欢海边" in prompt["system_prompt"]
    assert "evidence: chat.txt · 她 -> 我最喜欢海边" in prompt["system_prompt"]
    assert "原始资料片段" in prompt["system_prompt"]
    assert "chat.txt · 她: 说慢一点也没关系" in prompt["system_prompt"]
    assert prompt["source_chunk_count"] == 1
