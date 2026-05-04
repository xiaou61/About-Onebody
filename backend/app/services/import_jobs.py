import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import func, select

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.graphs.ingestion.graph import build_ingestion_graph
from backend.app.graphs.runtime import build_graph_config, build_ingestion_thread_id
from backend.app.models.import_job import ImportJob
from backend.app.models.import_source_chunk import ImportSourceChunk
from backend.app.models.memory_evidence import MemoryEvidence
from backend.app.models.memory_item import MemoryItem
from backend.app.models.persona_core import PersonaCore
from backend.app.models.subject import Subject
from backend.app.schemas.imports import (
    CreateImportJobRequest,
    ImportJobEvidencePreviewResponse,
    ImportJobInsightsResponse,
    ImportJobMemoryPreviewResponse,
)
from backend.app.services.memory.search import MemorySearchService
from backend.app.services.memory.source_chunk_search import SourceChunkSearchService
from backend.app.services.adapters.factory import build_memory_extractor
from backend.app.services.storage.local_fs import LocalFileStorageProvider
from backend.app.services.vector.embeddings import build_embedding_provider
from backend.app.services.vector.source_chunk_index import build_source_chunk_index
from backend.app.services.vector.qdrant_client import build_memory_index
from backend.app.repositories.memory_repository import MemoryRepository


MAX_IMPORT_UPLOAD_BYTES = 25 * 1024 * 1024
TEXT_IMPORT_EXTENSIONS = {".txt", ".json", ".csv", ".zip"}
TEXT_ENCODINGS = ("utf-8-sig", "utf-8", "gb18030")
SPEAKER_LINE_PATTERN = re.compile(r"^(?P<speaker>[^:：]{1,24})[:：]\s*(?P<text>.+)$")
TIMESTAMPED_LINE_PATTERN = re.compile(
    r"^\[?(?P<timestamp>\d{4}[-/]\d{1,2}[-/]\d{1,2}(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?)\]?"
    r"\s*(?P<speaker>[^:：]{1,24})[:：]\s*(?P<text>.+)$"
)
UPLOAD_RULES = {
    "chat": {
        "extensions": {".txt", ".json", ".csv", ".zip"},
        "mime_types": {
            "text/plain",
            "application/json",
            "text/csv",
            "application/zip",
            "application/x-zip-compressed",
        },
    },
    "image": {
        "extensions": {".jpg", ".jpeg", ".png", ".webp"},
        "mime_types": {"image/jpeg", "image/png", "image/webp"},
    },
    "video": {
        "extensions": {".mp4", ".mov", ".webm"},
        "mime_types": {"video/mp4", "video/quicktime", "video/webm"},
    },
    "audio": {
        "extensions": {".mp3", ".wav", ".ogg", ".m4a"},
        "mime_types": {"audio/mpeg", "audio/wav", "audio/x-wav", "audio/ogg", "audio/mp4"},
    },
    "archive": {
        "extensions": {".zip", ".txt", ".json", ".csv"},
        "mime_types": {
            "text/plain",
            "application/json",
            "text/csv",
            "application/zip",
            "application/x-zip-compressed",
        },
    },
}


class ImportJobService:
    def __init__(self, db: Session, storage: LocalFileStorageProvider) -> None:
        self.db = db
        self.storage = storage

    def create_job(self, payload: CreateImportJobRequest) -> ImportJob:
        subject = self.db.get(Subject, payload.subject_id)
        if subject is None:
            raise HTTPException(status_code=404, detail="Subject not found")

        job = ImportJob(
            user_id=subject.user_id,
            subject_id=subject.id,
            source_type=payload.source_type,
            original_filename=payload.original_filename,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def list_jobs(self, subject_id: Optional[str] = None) -> list[ImportJob]:
        query = select(ImportJob).order_by(ImportJob.created_at.desc())
        if subject_id:
            query = query.where(ImportJob.subject_id == subject_id)
        return list(self.db.scalars(query))

    def get_job(self, job_id: str) -> ImportJob:
        job = self.db.get(ImportJob, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Import job not found")
        return job

    def get_job_insights(self, job_id: str) -> ImportJobInsightsResponse:
        job = self.get_job(job_id)
        evidence_rows = list(
            self.db.execute(
                select(MemoryEvidence, MemoryItem)
                .join(MemoryItem, MemoryItem.id == MemoryEvidence.memory_id)
                .where(MemoryEvidence.source_id == job.id)
                .order_by(MemoryEvidence.created_at.desc())
            ).all()
        )
        source_chunk_count = int(
            self.db.scalar(
                select(func.count())
                .select_from(ImportSourceChunk)
                .where(ImportSourceChunk.import_job_id == job.id)
            )
            or 0
        )

        evidences = [row[0] for row in evidence_rows]
        memory_rows = [row[1] for row in evidence_rows]

        unique_memories = []
        seen_memory_ids = set()
        for memory in memory_rows:
            if memory.id in seen_memory_ids:
                continue
            seen_memory_ids.add(memory.id)
            unique_memories.append(memory)

        persona_core = None
        if unique_memories:
            persona_core = self.db.get(PersonaCore, unique_memories[0].persona_core_id)
        if persona_core is None:
            persona_core = self.find_persona_core(job.subject_id)

        memory_type_counts = {}
        for memory in unique_memories:
            memory_type = memory.memory_type
            memory_type_counts[memory_type] = memory_type_counts.get(memory_type, 0) + 1

        recent_memories = [
            ImportJobMemoryPreviewResponse.model_validate(memory) for memory in unique_memories[:4]
        ]
        recent_evidences = [
            ImportJobEvidencePreviewResponse(
                id=evidence.id,
                memory_id=memory.id,
                memory_type=memory.memory_type,
                memory_summary=memory.summary,
                label=evidence.label,
                excerpt=evidence.excerpt,
                created_at=evidence.created_at,
            )
            for evidence, memory in evidence_rows[:6]
        ]
        latest_evidence = evidences[0] if evidences else None

        return ImportJobInsightsResponse(
            job_id=job.id,
            persona_core_id=persona_core.id if persona_core is not None else None,
            persona_core_name=persona_core.name if persona_core is not None else None,
            memory_count=len(unique_memories),
            evidence_count=len(evidences),
            source_chunk_count=source_chunk_count,
            source_label=latest_evidence.label if latest_evidence is not None else None,
            latest_excerpt=latest_evidence.excerpt if latest_evidence is not None else None,
            memory_type_counts=memory_type_counts,
            recent_memories=recent_memories,
            recent_evidences=recent_evidences,
        )

    def validate_upload(self, job: ImportJob, upload: UploadFile, data: bytes) -> None:
        if len(data) > MAX_IMPORT_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Upload file too large")

        rules = UPLOAD_RULES.get(job.source_type)
        if rules is None:
            raise HTTPException(status_code=400, detail="Unsupported import source type")

        extension = Path(upload.filename or "").suffix.lower()
        if extension not in rules["extensions"]:
            raise HTTPException(status_code=400, detail="Invalid file extension for import type")

        mime_type = (upload.content_type or "").lower()
        if mime_type and mime_type not in rules["mime_types"] and mime_type != "application/octet-stream":
            raise HTTPException(status_code=400, detail="Invalid mime type for import type")

    async def save_upload(self, job_id: str, upload: UploadFile) -> dict[str, Any]:
        job = self.get_job(job_id)
        data = await upload.read()
        self.validate_upload(job=job, upload=upload, data=data)
        suffix = Path(upload.filename or "upload.bin").suffix or ".bin"
        relative_path = f"imports/{job_id}/{Path(upload.filename or f'upload{suffix}').name}"
        stored = self.storage.save_file(
            relative_path=relative_path,
            file_bytes=data,
            mime_type=upload.content_type or "application/octet-stream",
        )

        job.source_path = stored.relative_path
        job.original_filename = upload.filename
        job.status = "uploaded"
        self.db.add(job)
        self.db.commit()

        return {
            "relative_path": stored.relative_path,
            "mime_type": stored.mime_type,
            "size_bytes": stored.size_bytes,
        }

    def run_job(self, job_id: str) -> ImportJob:
        job = self.get_job(job_id)
        if not job.source_path:
            raise HTTPException(status_code=400, detail="Import job has no uploaded source file")
        if job.status == "processing":
            raise HTTPException(status_code=409, detail="Import job is already processing")
        if job.status == "completed":
            raise HTTPException(status_code=409, detail="Import job has already been processed")
        if job.source_type not in {"chat", "archive"}:
            raise HTTPException(status_code=400, detail="当前只支持聊天记录和资料包文本解析")
        if not self.storage.exists(relative_path=job.source_path):
            raise HTTPException(status_code=404, detail="Uploaded source file not found")

        subject = self.db.get(Subject, job.subject_id)
        if subject is None:
            raise HTTPException(status_code=404, detail="Subject not found")

        persona_core = self.get_or_create_persona_core(subject)
        source_payload = self.load_source_payload(job, default_speaker=subject.name or "她")
        if not source_payload:
            raise HTTPException(status_code=400, detail="导入内容为空，或暂不支持当前文件结构")
        self.persist_source_chunks(job=job, source_payload=source_payload)
        settings = get_settings()
        embedding_provider = build_embedding_provider(settings)
        memory_repo = MemoryRepository(self.db)
        SourceChunkSearchService(
            repo=memory_repo,
            embedding_provider=embedding_provider,
            vector_index=build_source_chunk_index(settings, embedding_provider=embedding_provider),
            default_limit=settings.rag_source_chunk_limit,
            scan_limit=settings.rag_source_chunk_scan_limit,
            candidate_multiplier=settings.rag_source_chunk_candidate_multiplier,
        ).index_chunks(memory_repo.list_source_chunks_for_import_job(import_job_id=job.id))

        job.status = "processing"
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)

        try:
            graph = build_ingestion_graph()
            graph.invoke(
                {
                    "job_id": job.id,
                    "user_id": job.user_id,
                    "subject_id": job.subject_id,
                    "persona_core_id": persona_core.id,
                    "subject_name": subject.name,
                    "source_name": job.original_filename or Path(job.source_path).name,
                    "source_payload": source_payload,
                },
                config=build_graph_config(thread_id=build_ingestion_thread_id(job.id)),
                context={
                    "memory_service": MemorySearchService(
                        MemoryRepository(self.db),
                        vector_index=build_memory_index(settings, embedding_provider=embedding_provider),
                        default_limit=settings.rag_memory_limit,
                        evidence_limit_per_memory=settings.rag_evidence_limit_per_memory,
                    ),
                    "memory_extractor": build_memory_extractor(settings),
                },
            )
        except HTTPException:
            self.mark_job_failed(job)
            raise
        except Exception as exc:
            self.mark_job_failed(job)
            raise HTTPException(status_code=500, detail="导入解析失败，请检查文件格式后重试") from exc

        job.status = "completed"
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def mark_job_failed(self, job: ImportJob) -> None:
        job.status = "failed"
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)

    def get_or_create_persona_core(self, subject: Subject) -> PersonaCore:
        persona_core = self.find_persona_core(subject.id)
        if persona_core is not None:
            return persona_core

        persona_core = PersonaCore(
            user_id=subject.user_id,
            subject_id=subject.id,
            name=f"{subject.name} · 基座",
            summary="由导入资料自动生成的初始人物基座。",
        )
        self.db.add(persona_core)
        self.db.commit()
        self.db.refresh(persona_core)
        return persona_core

    def find_persona_core(self, subject_id: str) -> Optional[PersonaCore]:
        query = (
            select(PersonaCore)
            .where(PersonaCore.subject_id == subject_id)
            .order_by(PersonaCore.is_active.desc(), PersonaCore.name.asc())
        )
        return self.db.scalars(query).first()

    def persist_source_chunks(self, *, job: ImportJob, source_payload: list[dict[str, Any]]) -> int:
        existing_hashes = set(
            self.db.scalars(
                select(ImportSourceChunk.content_hash)
                .where(ImportSourceChunk.import_job_id == job.id)
            )
        )
        inserted = 0
        for index, row in enumerate(source_payload):
            text = str(row.get("text") or "").strip()
            if not text:
                continue

            speaker = str(row.get("speaker") or "unknown").strip() or "unknown"
            timestamp = row.get("timestamp")
            source_name = str(row.get("source_name") or job.original_filename or "导入资料")
            content_hash = self.build_source_chunk_hash(
                source_name=source_name,
                speaker=speaker,
                timestamp=timestamp,
                text=text,
            )
            if content_hash in existing_hashes:
                continue

            existing_hashes.add(content_hash)
            self.db.add(
                ImportSourceChunk(
                    import_job_id=job.id,
                    user_id=job.user_id,
                    subject_id=job.subject_id,
                    chunk_index=index,
                    content_hash=content_hash,
                    source_name=source_name,
                    speaker=speaker,
                    content_text=text,
                    raw_timestamp=str(timestamp) if timestamp is not None else None,
                )
            )
            inserted += 1

        self.db.commit()
        return inserted

    def build_source_chunk_hash(
        self,
        *,
        source_name: str,
        speaker: str,
        timestamp: Any,
        text: str,
    ) -> str:
        raw = "\n".join(
            [
                source_name.strip(),
                speaker.strip(),
                str(timestamp or "").strip(),
                " ".join(text.split()),
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def load_source_payload(self, job: ImportJob, default_speaker: str) -> list[dict[str, Any]]:
        if not job.source_path:
            return []

        source_name = job.original_filename or Path(job.source_path).name
        extension = Path(job.source_path).suffix.lower()
        with self.storage.open_file(relative_path=job.source_path) as handle:
            data = handle.read()

        if extension == ".txt":
            return self.parse_txt_bytes(data, default_speaker=default_speaker, source_name=source_name)
        if extension == ".json":
            return self.parse_json_bytes(data, default_speaker=default_speaker, source_name=source_name)
        if extension == ".csv":
            return self.parse_csv_bytes(data, default_speaker=default_speaker, source_name=source_name)
        if extension == ".zip":
            return self.parse_zip_bytes(data, default_speaker=default_speaker, source_name=source_name)

        if extension not in TEXT_IMPORT_EXTENSIONS:
            raise HTTPException(status_code=400, detail="当前文件类型暂不支持自动解析")
        return []

    def decode_text_bytes(self, data: bytes) -> str:
        for encoding in TEXT_ENCODINGS:
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise HTTPException(status_code=400, detail="文件编码暂不支持，请优先使用 UTF-8 或 GB18030 文本")

    def parse_txt_bytes(
        self,
        data: bytes,
        *,
        default_speaker: str,
        source_name: str,
    ) -> list[dict[str, Any]]:
        content = self.decode_text_bytes(data)
        entries = []

        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            timestamp = None
            speaker = default_speaker
            text = line

            timestamp_match = TIMESTAMPED_LINE_PATTERN.match(line)
            if timestamp_match:
                timestamp = timestamp_match.group("timestamp")
                speaker = timestamp_match.group("speaker").strip() or default_speaker
                text = timestamp_match.group("text").strip()
            else:
                speaker_match = SPEAKER_LINE_PATTERN.match(line)
                if speaker_match:
                    speaker = speaker_match.group("speaker").strip() or default_speaker
                    text = speaker_match.group("text").strip()

            entries.append(
                {
                    "speaker": speaker,
                    "text": text,
                    "timestamp": timestamp,
                    "source_name": source_name,
                }
            )

        return entries

    def parse_json_bytes(
        self,
        data: bytes,
        *,
        default_speaker: str,
        source_name: str,
    ) -> list[dict[str, Any]]:
        content = self.decode_text_bytes(data)
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="JSON 文件内容无法解析") from exc

        if isinstance(parsed, dict):
            if isinstance(parsed.get("messages"), list):
                rows = parsed["messages"]
            elif isinstance(parsed.get("items"), list):
                rows = parsed["items"]
            else:
                rows = [parsed]
        elif isinstance(parsed, list):
            rows = parsed
        else:
            raise HTTPException(status_code=400, detail="JSON 文件结构暂不支持自动解析")

        entries = []
        for row in rows:
            if isinstance(row, str):
                text = row.strip()
                if text:
                    entries.append(
                        {
                            "speaker": default_speaker,
                            "text": text,
                            "timestamp": None,
                            "source_name": source_name,
                        }
                    )
                continue

            if not isinstance(row, dict):
                continue

            speaker = (
                row.get("speaker")
                or row.get("name")
                or row.get("from")
                or row.get("author")
                or default_speaker
            )
            text = row.get("text") or row.get("content") or row.get("message") or row.get("body")
            timestamp = row.get("timestamp") or row.get("created_at") or row.get("time")
            if text is None:
                continue

            normalized_text = str(text).strip()
            if not normalized_text:
                continue

            entries.append(
                {
                    "speaker": str(speaker).strip() or default_speaker,
                    "text": normalized_text,
                    "timestamp": timestamp,
                    "source_name": source_name,
                }
            )

        return entries

    def parse_csv_bytes(
        self,
        data: bytes,
        *,
        default_speaker: str,
        source_name: str,
    ) -> list[dict[str, Any]]:
        content = self.decode_text_bytes(data)
        stream = io.StringIO(content)
        reader = csv.DictReader(stream)
        entries = []

        if reader.fieldnames:
            for row in reader:
                speaker = (
                    row.get("speaker")
                    or row.get("name")
                    or row.get("from")
                    or row.get("author")
                    or default_speaker
                )
                text = row.get("text") or row.get("content") or row.get("message") or row.get("body")
                timestamp = row.get("timestamp") or row.get("created_at") or row.get("time")
                if text is None:
                    continue

                normalized_text = str(text).strip()
                if not normalized_text:
                    continue

                entries.append(
                    {
                        "speaker": str(speaker).strip() or default_speaker,
                        "text": normalized_text,
                        "timestamp": timestamp,
                        "source_name": source_name,
                    }
                )

        if entries:
            return entries

        stream.seek(0)
        fallback_reader = csv.reader(stream)
        for row in fallback_reader:
            if not row:
                continue
            if len(row) == 1:
                text = row[0].strip()
                speaker = default_speaker
                timestamp = None
            elif len(row) == 2:
                speaker = row[0].strip() or default_speaker
                text = row[1].strip()
                timestamp = None
            else:
                timestamp = row[0].strip() or None
                speaker = row[1].strip() or default_speaker
                text = row[2].strip()

            if not text:
                continue

            entries.append(
                {
                    "speaker": speaker,
                    "text": text,
                    "timestamp": timestamp,
                    "source_name": source_name,
                }
            )

        return entries

    def parse_zip_bytes(
        self,
        data: bytes,
        *,
        default_speaker: str,
        source_name: str,
    ) -> list[dict[str, Any]]:
        entries = []
        try:
            archive = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile as exc:
            raise HTTPException(status_code=400, detail="压缩包无法解压，请检查文件是否损坏") from exc

        with archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue

                extension = Path(info.filename).suffix.lower()
                if extension not in {".txt", ".json", ".csv"}:
                    continue

                child_source_name = f"{source_name} / {Path(info.filename).name}"
                member_data = archive.read(info.filename)
                if extension == ".txt":
                    entries.extend(
                        self.parse_txt_bytes(
                            member_data,
                            default_speaker=default_speaker,
                            source_name=child_source_name,
                        )
                    )
                elif extension == ".json":
                    entries.extend(
                        self.parse_json_bytes(
                            member_data,
                            default_speaker=default_speaker,
                            source_name=child_source_name,
                        )
                    )
                elif extension == ".csv":
                    entries.extend(
                        self.parse_csv_bytes(
                            member_data,
                            default_speaker=default_speaker,
                            source_name=child_source_name,
                        )
                    )

        return entries
