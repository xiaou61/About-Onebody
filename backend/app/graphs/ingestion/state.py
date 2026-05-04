from typing import Any, Dict, List, TypedDict


class IngestionState(TypedDict, total=False):
    job_id: str
    user_id: str
    subject_id: str
    persona_core_id: str
    subject_name: str
    import_job_id: str
    source_name: str
    source_payload: List[Dict[str, Any]]
    normalized_events: List[Dict[str, Any]]
    episodes: List[Dict[str, Any]]
    facts: List[Dict[str, Any]]
    style_samples: List[Dict[str, Any]]
    profile_traits: List[Dict[str, Any]]
    graph_meta: Dict[str, Any]


class IngestionRuntimeContext(TypedDict, total=False):
    memory_service: Any
    memory_extractor: Any
