from __future__ import annotations

from functools import lru_cache

from backend.app.graphs.ingestion.nodes import (
    extract_memories,
    merge_conflicts,
    normalize_source,
    persist_results,
    refresh_persona_core,
    register_import,
    segment_episodes,
)
from backend.app.graphs.ingestion.state import IngestionRuntimeContext, IngestionState
from backend.app.graphs.runtime import build_sequential_graph, get_checkpointer


@lru_cache(maxsize=1)
def build_ingestion_graph():
    return build_sequential_graph(
        IngestionState,
        [
            register_import,
            normalize_source,
            segment_episodes,
            extract_memories,
            merge_conflicts,
            persist_results,
            refresh_persona_core,
        ],
        checkpointer=get_checkpointer(),
        context_schema=IngestionRuntimeContext,
    )
