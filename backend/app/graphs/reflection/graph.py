from __future__ import annotations

from functools import lru_cache

from backend.app.graphs.reflection.nodes import (
    extract_durable_memories,
    load_recent_turns,
    store_reflection,
    update_profile_snapshot,
    update_relationship_state,
)
from backend.app.graphs.reflection.state import ReflectionState
from backend.app.graphs.runtime import build_sequential_graph, get_checkpointer


@lru_cache(maxsize=1)
def build_reflection_graph():
    return build_sequential_graph(
        ReflectionState,
        [
            load_recent_turns,
            extract_durable_memories,
            update_relationship_state,
            update_profile_snapshot,
            store_reflection,
        ],
        checkpointer=get_checkpointer(),
    )
