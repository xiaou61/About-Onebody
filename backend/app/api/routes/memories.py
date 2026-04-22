from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.agent import Agent
from backend.app.models.import_job import ImportJob
from backend.app.models.memory_item import MemoryItem
from backend.app.repositories.memory_repository import MemoryRepository
from backend.app.schemas.memory import (
    MemoryEvidenceResponse,
    MemoryHistoryResponse,
    MemoryImportSourceResponse,
    MemoryRecordResponse,
    MemoryRevisionResponse,
    MemoryUpdateRequest,
)


router = APIRouter(prefix="/api/memories", tags=["memories"])


def build_origin_summary(memory: MemoryItem, agent: Optional[Agent]) -> str:
    type_map = {
        "fact": "它更接近稳定事实，会优先参与后续检索。",
        "reflection": "它来自对话后的反思沉淀，偏向阶段性观察和关系理解。",
        "profile_trait": "它用于补充人物画像，会影响系统对她的整体侧写。",
        "style_sample": "它更偏向语气样本，主要影响表达方式和措辞取向。",
        "relationship": "它会参与关系状态理解，影响后续回复里的距离感和分寸。",
    }
    scope = "共享基座" if memory.agent_id is None else f"{agent.name if agent is not None else '当前分身'} 这个分身"
    type_note = type_map.get(memory.memory_type, "它会作为长期记忆的一部分参与后续上下文组装。")
    return f"这条记忆当前归在 {scope} 下。{type_note}"


@router.get("", response_model=list[MemoryRecordResponse])
def list_memories(
    agent_id: Optional[str] = None,
    memory_type: Optional[str] = None,
    query: Optional[str] = None,
    db: Session = Depends(get_db),
) -> list[MemoryRecordResponse]:
    persona_core_id = None
    if agent_id is not None:
        agent = db.get(Agent, agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="Agent not found")
        persona_core_id = agent.persona_core_id

    repo = MemoryRepository(db)
    memories = repo.list_catalog(
        persona_core_id=persona_core_id,
        agent_id=agent_id,
        memory_type=memory_type,
        query=query,
    )
    sorted_memories = sorted(
        memories,
        key=lambda item: (item.importance, item.confidence),
        reverse=True,
    )
    return [MemoryRecordResponse.model_validate(item) for item in sorted_memories]


@router.get("/{memory_id}", response_model=MemoryRecordResponse)
def get_memory(memory_id: str, db: Session = Depends(get_db)) -> MemoryRecordResponse:
    repo = MemoryRepository(db)
    memory = repo.get_by_id(memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return MemoryRecordResponse.model_validate(memory)


@router.get("/{memory_id}/history", response_model=MemoryHistoryResponse)
def get_memory_history(memory_id: str, db: Session = Depends(get_db)) -> MemoryHistoryResponse:
    repo = MemoryRepository(db)
    memory = repo.get_by_id(memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")

    agent = None
    if memory.agent_id is not None:
        agent = db.get(Agent, memory.agent_id)

    evidences = repo.list_evidences(memory_id=memory_id)
    revisions = repo.list_revisions(memory_id=memory_id)
    import_job_ids = {
        item.source_id
        for item in evidences
        if item.evidence_type in {"import_job", "import_file"} and item.source_id
    }
    import_jobs = []
    for import_job_id in import_job_ids:
        import_job = db.get(ImportJob, import_job_id)
        if import_job is not None:
            import_jobs.append(import_job)
    import_jobs.sort(key=lambda item: item.created_at, reverse=True)
    return MemoryHistoryResponse(
        memory_id=memory.id,
        origin_summary=build_origin_summary(memory, agent),
        evidences=[MemoryEvidenceResponse.model_validate(item) for item in evidences],
        revisions=[MemoryRevisionResponse.model_validate(item) for item in revisions],
        import_jobs=[MemoryImportSourceResponse.model_validate(item) for item in import_jobs],
    )


@router.patch("/{memory_id}", response_model=MemoryRecordResponse)
def update_memory(
    memory_id: str,
    payload: MemoryUpdateRequest,
    db: Session = Depends(get_db),
) -> MemoryRecordResponse:
    repo = MemoryRepository(db)
    memory = repo.get_by_id(memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")

    updated = repo.update(
        memory,
        summary=payload.summary,
        importance=payload.importance,
        confidence=payload.confidence,
        status=payload.status,
    )
    return MemoryRecordResponse.model_validate(updated)
