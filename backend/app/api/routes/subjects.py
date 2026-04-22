from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends

from backend.app.db.session import get_db
from backend.app.models.subject import Subject
from backend.app.schemas.subjects import SubjectResponse


router = APIRouter(prefix="/api/subjects", tags=["subjects"])


@router.get("", response_model=list[SubjectResponse])
def list_subjects(db: Session = Depends(get_db)) -> list[SubjectResponse]:
    subjects = list(db.scalars(select(Subject).order_by(Subject.name.asc())))
    return [SubjectResponse.model_validate(subject) for subject in subjects]
