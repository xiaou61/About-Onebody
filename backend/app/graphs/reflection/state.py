from typing import Any, Dict, List, TypedDict


class ReflectionState(TypedDict, total=False):
    agent_id: str
    session_id: str
    recent_turns: List[Dict[str, Any]]
    durable_memories: List[Dict[str, Any]]
    relationship_state: Dict[str, float]
    profile_snapshot: Dict[str, Any]
    reflection_record: Dict[str, Any]
    graph_meta: Dict[str, Any]
