from backend.app.graphs.ingestion.graph import build_ingestion_graph
from backend.app.graphs.runtime import build_graph_config, build_ingestion_thread_id


def test_ingestion_graph_creates_episode_and_fact() -> None:
    graph = build_ingestion_graph()

    state = graph.invoke(
        {
            "job_id": "job-1",
            "source_payload": [
                {
                    "speaker": "她",
                    "text": "我最喜欢海边",
                    "timestamp": "2024-05-01T10:00:00Z",
                }
            ],
        },
        config=build_graph_config(thread_id=build_ingestion_thread_id("job-1")),
        context={"memory_service": None},
    )

    assert len(state["episodes"]) == 1
    assert state["facts"][0]["predicate"] == "likes"
    assert state["facts"][0]["object"] == "海边"
    assert state["graph_meta"]["status"] == "completed"
    assert state["graph_meta"]["persisted_counts"]["episodes"] == 1
