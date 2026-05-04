from __future__ import annotations

from functools import lru_cache

from backend.app.graphs.chat.nodes import (
    assemble_prompt_context,
    enqueue_reflection,
    generate_response,
    load_agent_runtime,
    persist_session_turn,
    retrieve_relevant_memory,
)
from backend.app.graphs.chat.state import ChatRuntimeContext, ChatState
from backend.app.graphs.runtime import build_sequential_graph, get_checkpointer


@lru_cache(maxsize=1)
def build_chat_graph():
    return build_sequential_graph(
        ChatState,
        [
            load_agent_runtime,
            retrieve_relevant_memory,
            assemble_prompt_context,
            generate_response,
            persist_session_turn,
            enqueue_reflection,
        ],
        checkpointer=get_checkpointer(),
        context_schema=ChatRuntimeContext,
    )
