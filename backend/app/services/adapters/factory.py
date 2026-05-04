from __future__ import annotations

from backend.app.core.config import Settings
from backend.app.services.adapters.fake_llm import FakeLLM
from backend.app.services.adapters.openai_provider import (
    OpenAIMemoryExtractionClient,
    OpenAIRetrievalQueryPlannerClient,
    OpenAIResponsesLLM,
)
from backend.app.services.extractors.memory_extractor import MemoryExtractor
from backend.app.services.memory.query_planner import RetrievalQueryPlanner


def build_llm(settings: Settings):
    if settings.ai_provider.lower() == "openai" and settings.openai_api_key:
        return OpenAIResponsesLLM(
            api_key=settings.openai_api_key,
            model=settings.openai_response_model,
            base_url=settings.openai_base_url,
        )
    return FakeLLM()


def build_memory_extractor(settings: Settings) -> MemoryExtractor:
    if (
        settings.ai_provider.lower() == "openai"
        and settings.openai_api_key
        and settings.model_extraction_enabled
    ):
        return MemoryExtractor(
            model_client=OpenAIMemoryExtractionClient(
                api_key=settings.openai_api_key,
                model=settings.openai_response_model,
                base_url=settings.openai_base_url,
            )
        )
    return MemoryExtractor()


def build_retrieval_query_planner(settings: Settings) -> RetrievalQueryPlanner:
    if (
        settings.ai_provider.lower() == "openai"
        and settings.openai_api_key
        and settings.model_retrieval_planning_enabled
    ):
        return RetrievalQueryPlanner(
            model_client=OpenAIRetrievalQueryPlannerClient(
                api_key=settings.openai_api_key,
                model=settings.openai_response_model,
                base_url=settings.openai_base_url,
            )
        )
    return RetrievalQueryPlanner()
