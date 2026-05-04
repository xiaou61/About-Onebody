from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime, timezone
import functools
import inspect
import logging
from time import perf_counter
from typing import Any, Callable, Iterable
from uuid import uuid4

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from backend.app.core.config import Settings, get_settings


StateNode = Callable[..., dict[str, Any]]
logger = logging.getLogger(__name__)
_CHECKPOINTER_STACK = ExitStack()
_NODE_PHASES = {
    "load_agent_runtime": "setup",
    "retrieve_relevant_memory": "retrieval",
    "assemble_prompt_context": "retrieval",
    "generate_response": "generation",
    "persist_session_turn": "persistence",
    "enqueue_reflection": "reflection",
    "register_import": "setup",
    "normalize_source": "retrieval",
    "segment_episodes": "retrieval",
    "extract_memories": "retrieval",
    "merge_conflicts": "generation",
    "persist_results": "persistence",
    "refresh_persona_core": "reflection",
    "load_recent_turns": "setup",
    "extract_durable_memories": "retrieval",
    "update_relationship_state": "reflection",
    "update_profile_snapshot": "reflection",
    "store_reflection": "reflection",
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _as_dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _as_timeline(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def infer_stage_phase(node_name: str) -> str:
    return _NODE_PHASES.get(node_name, "processing")


def instrument_graph_update(
    *,
    state: dict[str, Any],
    updated_state: dict[str, Any],
    node_name: str,
    started_at: str,
    completed_at: str,
    duration_ms: int,
) -> dict[str, Any]:
    previous_meta = _as_dict(state.get("graph_meta"))
    incoming_meta = _as_dict(updated_state.get("graph_meta"))
    previous_stages = _as_dict(previous_meta.get("stages"))
    previous_timeline = _as_timeline(previous_meta.get("timeline"))
    incoming_stage_details = _as_dict(incoming_meta.pop("stage_details", {}))

    merged_meta = {**previous_meta, **incoming_meta}
    merged_meta.pop("stages", None)
    merged_meta.pop("timeline", None)

    stage_status = merged_meta.get("status")
    if not isinstance(stage_status, str) or not stage_status:
        stage_status = node_name

    stage_entry = {
        "node": node_name,
        "phase": infer_stage_phase(node_name),
        "status": stage_status,
        "started_at": started_at,
        "completed_at": completed_at,
        "duration_ms": duration_ms,
        **incoming_stage_details,
    }

    merged_meta["latest_node"] = node_name
    merged_meta["stages"] = {
        **previous_stages,
        node_name: stage_entry,
    }
    merged_meta["timeline"] = [
        *previous_timeline,
        stage_entry,
    ]

    return {
        **updated_state,
        "graph_meta": merged_meta,
    }


def wrap_node(node: StateNode) -> StateNode:
    """Normalize node signatures while preserving LangGraph runtime injection."""

    parameter_count = len(inspect.signature(node).parameters)

    if parameter_count >= 2:
        def runner(state: dict[str, Any], runtime: Any) -> dict[str, Any]:
            working_state = dict(state)
            started_at = _utc_now_iso()
            started = perf_counter()
            updated_state = node(working_state, runtime) or working_state
            completed_at = _utc_now_iso()
            duration_ms = max(0, round((perf_counter() - started) * 1000))
            return instrument_graph_update(
                state=working_state,
                updated_state=updated_state,
                node_name=getattr(node, "__name__", "graph_node"),
                started_at=started_at,
                completed_at=completed_at,
                duration_ms=duration_ms,
            )
    else:
        def runner(state: dict[str, Any]) -> dict[str, Any]:
            working_state = dict(state)
            started_at = _utc_now_iso()
            started = perf_counter()
            updated_state = node(working_state) or working_state
            completed_at = _utc_now_iso()
            duration_ms = max(0, round((perf_counter() - started) * 1000))
            return instrument_graph_update(
                state=working_state,
                updated_state=updated_state,
                node_name=getattr(node, "__name__", "graph_node"),
                started_at=started_at,
                completed_at=completed_at,
                duration_ms=duration_ms,
            )

    runner.__name__ = getattr(node, "__name__", "graph_node")
    return runner


def get_checkpointer() -> InMemorySaver:
    return _get_or_create_checkpointer()


def _build_memory_checkpointer() -> InMemorySaver:
    return InMemorySaver()


def _build_postgres_checkpointer(settings: Settings) -> Any:
    if not settings.langgraph_checkpointer_db_uri:
        raise RuntimeError("LANGGRAPH_CHECKPOINTER_DB_URI is required when using postgres checkpointer.")

    try:
        from langgraph.checkpoint.postgres import PostgresSaver
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Postgres checkpointer requires the langgraph-checkpoint-postgres package."
        ) from exc

    checkpointer = _CHECKPOINTER_STACK.enter_context(
        PostgresSaver.from_conn_string(settings.langgraph_checkpointer_db_uri)
    )
    setup = getattr(checkpointer, "setup", None)
    if callable(setup):
        setup()
    return checkpointer


def _build_checkpointer(settings: Settings) -> Any:
    backend = settings.langgraph_checkpointer_backend.strip().lower()
    if backend == "memory":
        return _build_memory_checkpointer()
    if backend == "postgres":
        logger.info("Initializing LangGraph postgres checkpointer.")
        return _build_postgres_checkpointer(settings)
    raise RuntimeError(
        f"Unsupported LANGGRAPH_CHECKPOINTER_BACKEND '{settings.langgraph_checkpointer_backend}'."
    )


def _get_or_create_checkpointer() -> Any:
    return _load_checkpointer()


@functools.lru_cache(maxsize=1)
def _load_checkpointer() -> Any:
    settings = get_settings()
    checkpointer = _build_checkpointer(settings)
    logger.info(
        "LangGraph checkpointer ready with backend=%s.",
        settings.langgraph_checkpointer_backend,
    )
    return checkpointer


def build_graph_config(*, thread_id: str) -> RunnableConfig:
    return {"configurable": {"thread_id": thread_id}}


def build_chat_thread_id(agent_id: str, session_id: str | None = None) -> str:
    if session_id:
        return f"chat:{agent_id}:{session_id}"
    return f"chat:{agent_id}:request:{uuid4().hex}"


def build_reflection_thread_id(agent_id: str, session_id: str | None = None) -> str:
    return f"reflection:{agent_id}:{session_id or 'adhoc'}"


def build_ingestion_thread_id(job_id: str) -> str:
    return f"ingestion:{job_id}"


def build_sequential_graph(
    state_type: type[Any],
    nodes: Iterable[StateNode],
    *,
    checkpointer: InMemorySaver | None = None,
    context_schema: type[Any] | None = None,
):
    builder = StateGraph(state_type, context_schema=context_schema)
    previous = START

    for node in nodes:
        node_name = getattr(node, "__name__", "graph_node")
        builder.add_node(node_name, wrap_node(node))
        builder.add_edge(previous, node_name)
        previous = node_name

    builder.add_edge(previous, END)
    return builder.compile(checkpointer=checkpointer)
