from __future__ import annotations

from backend.app.graphs.reflection.state import ReflectionState
from backend.app.services.profile_snapshot_builder import ProfileSnapshotBuilder
from backend.app.services.relationship_updater import RelationshipUpdater


relationship_updater = RelationshipUpdater()
profile_snapshot_builder = ProfileSnapshotBuilder()


def update_graph_meta(state: ReflectionState, **changes: object) -> dict[str, object]:
    return {
        **state.get("graph_meta", {}),
        **changes,
    }


def load_recent_turns(state: ReflectionState) -> ReflectionState:
    return {
        "graph_meta": {
            "status": "loaded",
            "stage_details": {
                "turn_count": len(state.get("recent_turns", [])),
            },
        }
    }


def extract_durable_memories(state: ReflectionState) -> ReflectionState:
    memories = []
    for turn in state.get("recent_turns", []):
        content = turn.get("content", "")
        if "谢谢" in content or "陪" in content:
            memories.append({"memory_type": "reflection", "summary": content})
    return {
        "durable_memories": memories,
        "graph_meta": update_graph_meta(
            state,
            status="memories_extracted",
            stage_details={
                "durable_memories": len(memories),
            },
        ),
    }


def update_relationship_state(state: ReflectionState) -> ReflectionState:
    return {
        "relationship_state": relationship_updater.update(state.get("recent_turns", [])),
        "graph_meta": update_graph_meta(
            state,
            status="relationship_updated",
            stage_details={
                "turn_count": len(state.get("recent_turns", [])),
            },
        ),
    }


def update_profile_snapshot(state: ReflectionState) -> ReflectionState:
    return {
        "profile_snapshot": profile_snapshot_builder.build(
            state.get("recent_turns", []),
            state.get("durable_memories", []),
        ),
        "graph_meta": update_graph_meta(
            state,
            status="profile_updated",
            stage_details={
                "durable_memories": len(state.get("durable_memories", [])),
            },
        ),
    }


def store_reflection(state: ReflectionState) -> ReflectionState:
    return {
        "reflection_record": {
            "session_id": state.get("session_id"),
            "agent_id": state.get("agent_id"),
            "summary": state["profile_snapshot"]["summary"],
            "relationship_state": state["relationship_state"],
        },
        "graph_meta": update_graph_meta(
            state,
            status="completed",
            stage_details={
                "summary_chars": len(state["profile_snapshot"]["summary"]),
            },
        ),
    }
