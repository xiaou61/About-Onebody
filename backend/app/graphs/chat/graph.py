from __future__ import annotations

from typing import Callable, Iterable, List

from backend.app.graphs.chat.nodes import (
    assemble_prompt_context,
    enqueue_reflection,
    generate_response,
    load_agent_runtime,
    persist_session_turn,
    retrieve_relevant_memory,
)
from backend.app.graphs.chat.state import ChatState


StateNode = Callable[[ChatState], ChatState]


class SequentialChatGraph:
    def __init__(self, nodes: Iterable[StateNode]) -> None:
        self.nodes: List[StateNode] = list(nodes)

    def invoke(self, state: ChatState) -> ChatState:
        current = dict(state)
        for node in self.nodes:
            current = node(current)
        return current


def build_chat_graph() -> SequentialChatGraph:
    return SequentialChatGraph(
        [
            load_agent_runtime,
            retrieve_relevant_memory,
            assemble_prompt_context,
            generate_response,
            persist_session_turn,
            enqueue_reflection,
        ]
    )
