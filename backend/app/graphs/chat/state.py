from typing import Any, Dict, List, Optional, TypedDict


class ChatState(TypedDict, total=False):
    agent_id: str
    session_id: Optional[str]
    user_message: str
    runtime: Dict[str, Any]
    retrieval_plan: Dict[str, Any]
    relevant_memories: List[Dict[str, Any]]
    source_chunks: List[Dict[str, Any]]
    assembled_context: Dict[str, Any]
    assistant_message: str
    persisted_messages: List[Dict[str, Any]]
    reflection_result: Dict[str, Any]
    graph_meta: Dict[str, Any]


class ChatRuntimeContext(TypedDict, total=False):
    db: Any
    memory_service: Any
    source_chunk_service: Any
    llm: Any
    retrieval_query_planner: Any
