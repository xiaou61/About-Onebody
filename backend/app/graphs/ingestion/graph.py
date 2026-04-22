from __future__ import annotations

from typing import Callable, Iterable, List

from backend.app.graphs.ingestion.nodes import (
    extract_memories,
    merge_conflicts,
    normalize_source,
    persist_results,
    refresh_persona_core,
    register_import,
    segment_episodes,
)
from backend.app.graphs.ingestion.state import IngestionState


StateNode = Callable[[IngestionState], IngestionState]


class SequentialIngestionGraph:
    """A lightweight LangGraph-compatible fallback for Python 3.9.

    LangGraph currently requires Python 3.10+, so on Python 3.9 we keep the same
    graph-shaped boundary and `.invoke()` call style with a tiny sequential runner.
    Once the runtime upgrades, `build_ingestion_graph()` can switch to real
    LangGraph compilation without changing callers or tests.
    """

    def __init__(self, nodes: Iterable[StateNode]) -> None:
        self.nodes: List[StateNode] = list(nodes)

    def invoke(self, state: IngestionState) -> IngestionState:
        current = dict(state)
        for node in self.nodes:
            current = node(current)
        return current


def build_ingestion_graph() -> SequentialIngestionGraph:
    return SequentialIngestionGraph(
        [
            register_import,
            normalize_source,
            segment_episodes,
            extract_memories,
            merge_conflicts,
            persist_results,
            refresh_persona_core,
        ]
    )
