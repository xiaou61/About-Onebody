from __future__ import annotations

from backend.app.graphs.reflection.state import ReflectionState
from backend.app.services.profile_snapshot_builder import ProfileSnapshotBuilder
from backend.app.services.relationship_updater import RelationshipUpdater


relationship_updater = RelationshipUpdater()
profile_snapshot_builder = ProfileSnapshotBuilder()


def load_recent_turns(state: ReflectionState) -> ReflectionState:
    state["graph_meta"] = {"status": "loaded"}
    return state


def extract_durable_memories(state: ReflectionState) -> ReflectionState:
    memories = []
    for turn in state.get("recent_turns", []):
        content = turn.get("content", "")
        if "谢谢" in content or "陪" in content:
            memories.append({"memory_type": "reflection", "summary": content})
    state["durable_memories"] = memories
    state["graph_meta"]["status"] = "memories_extracted"
    return state


def update_relationship_state(state: ReflectionState) -> ReflectionState:
    state["relationship_state"] = relationship_updater.update(state.get("recent_turns", []))
    state["graph_meta"]["status"] = "relationship_updated"
    return state


def update_profile_snapshot(state: ReflectionState) -> ReflectionState:
    state["profile_snapshot"] = profile_snapshot_builder.build(
        state.get("recent_turns", []),
        state.get("durable_memories", []),
    )
    state["graph_meta"]["status"] = "profile_updated"
    return state


def store_reflection(state: ReflectionState) -> ReflectionState:
    state["reflection_record"] = {
        "session_id": state.get("session_id"),
        "agent_id": state.get("agent_id"),
        "summary": state["profile_snapshot"]["summary"],
        "relationship_state": state["relationship_state"],
    }
    state["graph_meta"]["status"] = "completed"
    return state
