from __future__ import annotations

from typing import Callable, Iterable, List

from backend.app.graphs.reflection.nodes import (
    extract_durable_memories,
    load_recent_turns,
    store_reflection,
    update_profile_snapshot,
    update_relationship_state,
)
from backend.app.graphs.reflection.state import ReflectionState


StateNode = Callable[[ReflectionState], ReflectionState]


class SequentialReflectionGraph:
    def __init__(self, nodes: Iterable[StateNode]) -> None:
        self.nodes: List[StateNode] = list(nodes)

    def invoke(self, state: ReflectionState) -> ReflectionState:
        current = dict(state)
        for node in self.nodes:
            current = node(current)
        return current


def build_reflection_graph() -> SequentialReflectionGraph:
    return SequentialReflectionGraph(
        [
            load_recent_turns,
            extract_durable_memories,
            update_relationship_state,
            update_profile_snapshot,
            store_reflection,
        ]
    )
