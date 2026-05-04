from backend.app.graphs.reflection.graph import build_reflection_graph
from backend.app.graphs.runtime import build_graph_config, build_reflection_thread_id


def test_reflection_graph_updates_relationship_and_profile() -> None:
    graph = build_reflection_graph()

    result = graph.invoke(
        {
            "agent_id": "agent-1",
            "session_id": "session-1",
            "recent_turns": [
                {"role": "user", "content": "谢谢你一直陪我"},
                {"role": "assistant", "content": "我会一直在"},
            ],
        },
        config=build_graph_config(
            thread_id=build_reflection_thread_id(agent_id="agent-1", session_id="session-1")
        ),
    )

    assert result["relationship_state"]["trust"] > 0
    assert result["profile_snapshot"]["summary"]
    assert result["graph_meta"]["status"] == "completed"
