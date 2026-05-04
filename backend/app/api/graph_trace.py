from __future__ import annotations

from typing import Any

from backend.app.schemas.chat import (
    ChatGraphCheckpointResponse,
    ChatGraphHistoryCheckpointResponse,
    ChatGraphTraceResponse,
    ChatGraphWarningResponse,
)


def build_stage_response(payload: object) -> ChatGraphCheckpointResponse:
    data = dict(payload) if isinstance(payload, dict) else {}
    return ChatGraphCheckpointResponse.model_validate(data)


def build_trace_warnings(
    *,
    status: str,
    latest_node: str | None,
    stages: dict[str, ChatGraphCheckpointResponse],
    values: dict[str, Any],
    timeline: list[ChatGraphCheckpointResponse],
    reflection_enqueued: bool | None,
    reflection_status: str | None,
) -> list[ChatGraphWarningResponse]:
    warnings: list[ChatGraphWarningResponse] = []
    stage_names = set(stages.keys())
    timeline_names = {stage.node for stage in timeline}
    observed_nodes = stage_names | timeline_names

    graph_kind = "generic"
    if values.get("job_id") is not None or observed_nodes & {
        "register_import",
        "normalize_source",
        "extract_memories",
        "persist_results",
    }:
        graph_kind = "ingestion"
    elif observed_nodes & {
        "load_recent_turns",
        "extract_durable_memories",
        "store_reflection",
    }:
        graph_kind = "reflection"
    elif values.get("session_id") is not None or observed_nodes & {
        "load_agent_runtime",
        "retrieve_relevant_memory",
        "assemble_prompt_context",
        "persist_session_turn",
    }:
        graph_kind = "chat"

    if status == "completed" and len(timeline) == 0:
        warnings.append(
            ChatGraphWarningResponse(
                code="empty_timeline_completed",
                message="流程状态显示已完成，但没有任何 timeline 轨迹。",
                level="critical",
                node=latest_node,
            )
        )

    if status == "completed" and not latest_node:
        warnings.append(
            ChatGraphWarningResponse(
                code="missing_latest_node",
                message="流程状态显示已完成，但没有记录 latest_node。",
                level="critical",
            )
        )

    if (status != "unavailable" or len(timeline) > 0) and len(stages) == 0:
        warnings.append(
            ChatGraphWarningResponse(
                code="missing_stage_map",
                message="当前快照缺少 stages 映射，无法稳定还原图节点状态。",
                level="critical",
                node=latest_node,
            )
        )

    required_persistence_stage = None
    if graph_kind == "chat":
        required_persistence_stage = "persist_session_turn"
    elif graph_kind == "ingestion":
        required_persistence_stage = "persist_results"

    if (
        status == "completed"
        and required_persistence_stage
        and required_persistence_stage not in observed_nodes
    ):
        warnings.append(
            ChatGraphWarningResponse(
                code="missing_persistence_stage",
                message=f"流程已完成，但缺少关键持久化阶段 {required_persistence_stage}。",
                level="critical",
                node=required_persistence_stage,
            )
        )

    for stage in timeline:
        if isinstance(stage.duration_ms, int) and stage.duration_ms >= 250:
            warnings.append(
                ChatGraphWarningResponse(
                    code="slow_stage",
                    message=f"{stage.node} 耗时偏高（{stage.duration_ms} ms）",
                    level="warning",
                    node=stage.node,
                )
            )

    relevant_memories = values.get("relevant_memories")
    if isinstance(relevant_memories, list) and len(relevant_memories) == 0:
        warnings.append(
            ChatGraphWarningResponse(
                code="empty_memory_hits",
                message="本轮没有检索到相关长期记忆。",
                level="info",
                node="retrieve_relevant_memory",
            )
        )

    persisted_messages = values.get("persisted_messages")
    if isinstance(persisted_messages, list) and len(persisted_messages) == 0:
        warnings.append(
            ChatGraphWarningResponse(
                code="no_persisted_messages",
                message="当前流程没有写入任何会话消息。",
                level="warning",
                node="persist_session_turn",
            )
        )

    graph_meta = values.get("graph_meta")
    meta = dict(graph_meta) if isinstance(graph_meta, dict) else {}
    persisted_counts = meta.get("persisted_counts")
    if isinstance(persisted_counts, dict) and persisted_counts.get("memory_items") == 0:
        warnings.append(
            ChatGraphWarningResponse(
                code="no_persisted_memories",
                message="这次导入没有沉淀出新的记忆条目。",
                level="info",
                node="persist_results",
            )
        )

    reflection_result = values.get("reflection_result")
    if reflection_enqueued and reflection_status == "completed":
        durable_memories = None
        if isinstance(reflection_result, dict):
            result_memories = reflection_result.get("durable_memories")
            if isinstance(result_memories, list):
                durable_memories = len(result_memories)
        if durable_memories == 0:
            warnings.append(
                ChatGraphWarningResponse(
                    code="empty_reflection_memories",
                    message="反思流程已完成，但没有沉淀出新的长期记忆。",
                    level="info",
                    node="enqueue_reflection",
                )
            )

    return warnings


def build_trace_response(values: dict[str, Any]) -> ChatGraphTraceResponse:
    graph_meta = values.get("graph_meta")
    meta = dict(graph_meta) if isinstance(graph_meta, dict) else {}
    stages = meta.get("stages")
    timeline = meta.get("timeline")
    built_stages = {
        str(key): build_stage_response(item)
        for key, item in (stages.items() if isinstance(stages, dict) else [])
        if isinstance(item, dict)
    }
    built_timeline = [
        build_stage_response(item)
        for item in timeline
        if isinstance(item, dict)
    ] if isinstance(timeline, list) else []
    status = str(meta.get("status", "unavailable"))
    latest_node = meta.get("latest_node") if isinstance(meta.get("latest_node"), str) else None
    reflection_enqueued = meta.get("reflection_enqueued") if isinstance(meta.get("reflection_enqueued"), bool) else None
    reflection_status = meta.get("reflection_status") if isinstance(meta.get("reflection_status"), str) else None
    return ChatGraphTraceResponse(
        status=status,
        latest_node=latest_node,
        stages=built_stages,
        timeline=built_timeline,
        warnings=build_trace_warnings(
            status=status,
            latest_node=latest_node,
            stages=built_stages,
            values=values,
            timeline=built_timeline,
            reflection_enqueued=reflection_enqueued,
            reflection_status=reflection_status,
        ),
        reflection_enqueued=reflection_enqueued,
        reflection_status=reflection_status,
    )


def build_graph_history_checkpoint_response(snapshot) -> ChatGraphHistoryCheckpointResponse:
    configurable = dict(snapshot.config.get("configurable", {}))
    values = dict(snapshot.values)
    trace = build_trace_response(values)
    return ChatGraphHistoryCheckpointResponse(
        thread_id=str(configurable.get("thread_id", "")),
        checkpoint_id=configurable.get("checkpoint_id"),
        created_at=str(getattr(snapshot, "created_at", "")) or None,
        next_nodes=list(snapshot.next or ()),
        status=trace.status,
        latest_node=trace.latest_node,
        trace=trace,
        values=values,
    )
