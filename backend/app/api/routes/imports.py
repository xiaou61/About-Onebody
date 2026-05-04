from typing import Optional

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.api.graph_trace import build_graph_history_checkpoint_response
from backend.app.core.config import get_settings
from backend.app.db.session import get_db
from backend.app.graphs.ingestion.graph import build_ingestion_graph
from backend.app.graphs.runtime import build_graph_config, build_ingestion_thread_id
from backend.app.schemas.chat import ChatGraphHistoryResponse
from backend.app.schemas.imports import (
    CreateImportJobRequest,
    ImportJobInsightsResponse,
    ImportJobResponse,
    UploadImportAssetResponse,
)
from backend.app.services.import_jobs import ImportJobService
from backend.app.services.storage.local_fs import LocalFileStorageProvider


router = APIRouter(prefix="/api/imports", tags=["imports"])


def get_import_job_service(db: Session = Depends(get_db)) -> ImportJobService:
    settings = get_settings()
    storage = LocalFileStorageProvider(settings.storage_root)
    return ImportJobService(db=db, storage=storage)


@router.post("", response_model=ImportJobResponse, status_code=status.HTTP_201_CREATED)
def create_import_job(
    payload: CreateImportJobRequest,
    service: ImportJobService = Depends(get_import_job_service),
) -> ImportJobResponse:
    job = service.create_job(payload)
    return ImportJobResponse.model_validate(job)


@router.get("", response_model=list[ImportJobResponse])
def list_import_jobs(
    subject_id: Optional[str] = None,
    service: ImportJobService = Depends(get_import_job_service),
) -> list[ImportJobResponse]:
    jobs = service.list_jobs(subject_id=subject_id)
    return [ImportJobResponse.model_validate(job) for job in jobs]


@router.get("/{job_id}", response_model=ImportJobResponse)
def get_import_job(
    job_id: str,
    service: ImportJobService = Depends(get_import_job_service),
) -> ImportJobResponse:
    job = service.get_job(job_id)
    return ImportJobResponse.model_validate(job)


@router.get("/{job_id}/insights", response_model=ImportJobInsightsResponse)
def get_import_job_insights(
    job_id: str,
    service: ImportJobService = Depends(get_import_job_service),
) -> ImportJobInsightsResponse:
    return service.get_job_insights(job_id)


@router.get("/{job_id}/graph", response_model=ChatGraphHistoryResponse)
def get_import_job_graph(
    job_id: str,
    service: ImportJobService = Depends(get_import_job_service),
) -> ChatGraphHistoryResponse:
    job = service.get_job(job_id)
    graph = build_ingestion_graph()
    thread_id = build_ingestion_thread_id(job.id)
    config = build_graph_config(thread_id=thread_id)
    current = graph.get_state(config)
    history = list(graph.get_state_history(config))

    return ChatGraphHistoryResponse(
        session_id=job.id,
        thread_id=thread_id,
        current=build_graph_history_checkpoint_response(current),
        history=[build_graph_history_checkpoint_response(item) for item in history],
    )


@router.post("/{job_id}/run", response_model=ImportJobResponse)
def run_import_job(
    job_id: str,
    service: ImportJobService = Depends(get_import_job_service),
) -> ImportJobResponse:
    job = service.run_job(job_id)
    return ImportJobResponse.model_validate(job)


@router.post(
    "/{job_id}/upload",
    response_model=UploadImportAssetResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_import_asset(
    job_id: str,
    file: UploadFile = File(...),
    service: ImportJobService = Depends(get_import_job_service),
) -> UploadImportAssetResponse:
    result = await service.save_upload(job_id=job_id, upload=file)
    return UploadImportAssetResponse.model_validate(result)
