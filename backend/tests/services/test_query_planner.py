from backend.app.services.memory.query_planner import RetrievalQueryPlanner


class FakeQueryPlannerClient:
    def plan_query(self, *, query: str, persona_summary: str | None = None) -> dict:
        return {
            "semantic_query": f"{query} 的长期记忆线索",
            "keywords": ["海边", "旧照片", "安静"],
            "expanded_queries": ["她在海边相关场景里的偏好"],
        }


def test_local_query_planner_adds_cjk_phrase_keywords() -> None:
    plan = RetrievalQueryPlanner().plan("她以前为什么总提旧照片和海边？")

    assert plan.source == "local"
    assert plan.semantic_query == "她以前为什么总提旧照片和海边？"
    assert "旧照片" in plan.as_search_text()
    assert "海边" in plan.as_search_text()


def test_model_query_planner_normalizes_model_payload() -> None:
    plan = RetrievalQueryPlanner(model_client=FakeQueryPlannerClient()).plan(
        "她以前为什么总提海边？",
        persona_summary="喜欢慢节奏谈话",
    )

    assert plan.source == "model"
    assert plan.semantic_query == "她以前为什么总提海边？ 的长期记忆线索"
    assert plan.keywords == ["海边", "旧照片", "安静"]
    assert "她在海边相关场景里的偏好" in plan.as_search_text()
