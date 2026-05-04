from functools import lru_cache
import os

from pydantic import BaseModel


def _env_int(name: str, default: int, *, minimum: int = 1) -> int:
    try:
        return max(minimum, int(os.getenv(name, str(default))))
    except ValueError:
        return default


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "About Her API")
    environment: str = os.getenv("APP_ENV", "development")
    storage_root: str = os.getenv("STORAGE_ROOT", "storage")
    ai_provider: str = os.getenv("AI_PROVIDER", "local")
    model_extraction_enabled: bool = os.getenv("MODEL_EXTRACTION_ENABLED", "false").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    model_retrieval_planning_enabled: bool = os.getenv("MODEL_RETRIEVAL_PLANNING_ENABLED", "false").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    openai_base_url: str | None = os.getenv("OPENAI_BASE_URL")
    openai_response_model: str = os.getenv("OPENAI_RESPONSE_MODEL", os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    openai_embedding_model: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    rag_memory_limit: int = _env_int("RAG_MEMORY_LIMIT", 8)
    rag_evidence_limit_per_memory: int = _env_int("RAG_EVIDENCE_LIMIT_PER_MEMORY", 2)
    rag_source_chunk_limit: int = _env_int("RAG_SOURCE_CHUNK_LIMIT", 4)
    rag_source_chunk_scan_limit: int = _env_int("RAG_SOURCE_CHUNK_SCAN_LIMIT", 200)
    rag_source_chunk_candidate_multiplier: int = _env_int("RAG_SOURCE_CHUNK_CANDIDATE_MULTIPLIER", 12)
    vector_backend: str = os.getenv("VECTOR_BACKEND", "local")
    qdrant_url: str | None = os.getenv("QDRANT_URL")
    qdrant_api_key: str | None = os.getenv("QDRANT_API_KEY")
    qdrant_collection: str = os.getenv("QDRANT_COLLECTION", "about_onebody_memories")
    qdrant_source_chunk_collection: str = os.getenv("QDRANT_SOURCE_CHUNK_COLLECTION", "about_onebody_source_chunks")
    langgraph_checkpointer_backend: str = os.getenv("LANGGRAPH_CHECKPOINTER_BACKEND", "memory")
    langgraph_checkpointer_db_uri: str | None = os.getenv("LANGGRAPH_CHECKPOINTER_DB_URI")


@lru_cache
def get_settings() -> Settings:
    return Settings()
