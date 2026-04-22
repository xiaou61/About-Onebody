from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.persona_core import PersonaCore
from backend.app.schemas.agents import PersonaCoreBuildRequest, PersonaCoreResponse
from backend.app.services.persona_builder import PersonaBuilder


router = APIRouter(prefix="/api/persona-cores", tags=["persona-cores"])


@router.post("/build", response_model=PersonaCoreResponse, status_code=status.HTTP_201_CREATED)
def build_persona_core(
    payload: PersonaCoreBuildRequest,
    db: Session = Depends(get_db),
) -> PersonaCoreResponse:
    persona = PersonaCore(
        user_id=payload.user_id,
        subject_id=payload.subject_id,
        name=payload.name,
        summary=payload.summary,
    )
    db.add(persona)
    db.commit()
    db.refresh(persona)

    builder = PersonaBuilder(
        template_root=Path("personas/templates/base"),
        output_root=Path("personas/generated"),
    )
    builder.materialize(persona_id=persona.id, persona_name=persona.name)

    return PersonaCoreResponse.model_validate(persona)


@router.get("", response_model=list[PersonaCoreResponse])
def list_persona_cores(db: Session = Depends(get_db)) -> list[PersonaCoreResponse]:
    rows = list(db.scalars(select(PersonaCore)))
    return [PersonaCoreResponse.model_validate(row) for row in rows]


@router.get("/{persona_core_id}", response_model=PersonaCoreResponse)
def get_persona_core(persona_core_id: str, db: Session = Depends(get_db)) -> PersonaCoreResponse:
    row = db.get(PersonaCore, persona_core_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Persona core not found")
    return PersonaCoreResponse.model_validate(row)
