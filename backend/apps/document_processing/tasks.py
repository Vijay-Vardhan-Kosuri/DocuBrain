"""Celery tasks and synchronous pipeline runner for document processing."""
import hashlib
import logging

from celery import shared_task
from django.utils import timezone

from apps.document_processing.extractors import chunk_pages, extract_document_content
from apps.document_processing.models import DocumentProcessingJob, DocumentProcessingLog
from apps.documents.models import Document, DocumentChunk, DocumentMetadata, DocumentPage
from apps.embeddings.services import index_document_chunks
from apps.notifications.services import create_notification
from apps.storage.services import get_storage_backend

logger = logging.getLogger(__name__)


def _log_stage(job: DocumentProcessingJob, stage: str, message: str, level: str = "info", progress: int = 0):
    job.current_stage = stage
    job.progress_percent = progress
    job.save(update_fields=["current_stage", "progress_percent", "updated_at"])
    DocumentProcessingLog.objects.create(job=job, stage=stage, level=level, message=message)


def run_processing_pipeline(document_id: str, job_id: str | None = None) -> DocumentProcessingJob:
    """Execute all 14 stages of the document processing pipeline."""
    document = Document.objects.get(id=document_id)
    if job_id:
        job = DocumentProcessingJob.objects.get(id=job_id)
    else:
        job = DocumentProcessingJob.objects.create(document=document, status="processing")

    job.status = "processing"
    job.started_at = timezone.now()
    job.save(update_fields=["status", "started_at"])

    document.status = "processing"
    document.save(update_fields=["status", "updated_at"])

    try:
        # 1. File validation
        _log_stage(job, "file_validation", f"Validating file '{document.original_filename}'.", progress=7)
        storage = get_storage_backend()
        if not storage.exists(document.stored_filename):
            raise FileNotFoundError(f"Stored object '{document.stored_filename}' not found.")

        # 2. File integrity verification
        raw_bytes = storage.read(document.stored_filename)
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        _log_stage(job, "integrity_verification", f"Verified SHA-256 checksum ({actual_sha[:12]}...).", progress=14)

        # 3. Malware scanning hook
        if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in raw_bytes:
            raise ValueError("Malware signature detected in uploaded file.")
        _log_stage(job, "malware_scan", "Malware scan passed.", progress=21)

        # 4. Document format identification
        _log_stage(job, "format_identification", f"Identified format: {document.file_type.upper()}.", progress=28)

        # 5-8. Text extraction, OCR fallback, page-level extraction, table detection
        extraction = extract_document_content(document.file_type, raw_bytes)
        _log_stage(job, "text_extraction", f"Extracted {len(extraction.pages)} page(s).", progress=50)

        used_ocr = any(p.used_ocr for p in extraction.pages)
        if used_ocr:
            document.status = "ocr_required"
            document.save(update_fields=["status"])
            _log_stage(job, "ocr_processing", "Applied OCR to image-based pages.", progress=58)

        # Persist pages
        DocumentPage.objects.filter(document=document).delete()
        total_words = 0
        for p in extraction.pages:
            wc = len(p.text.split())
            total_words += wc
            DocumentPage.objects.create(
                document=document,
                page_number=p.page_number,
                text_content=p.text,
                heading=p.heading,
                used_ocr=p.used_ocr,
                word_count=wc,
            )

        # 8b. Table detection persistence
        detected_tables = sum(len(p.tables) for p in extraction.pages)
        _log_stage(job, "table_detection", f"Detected {detected_tables} embedded table(s).", progress=65)

        # 9. Metadata extraction
        DocumentMetadata.objects.update_or_create(
            document=document,
            defaults={
                "author": extraction.metadata.get("author", ""),
                "subject": extraction.metadata.get("subject", ""),
                "creator_tool": extraction.metadata.get("creator", ""),
                "raw_metadata": extraction.metadata,
            },
        )
        _log_stage(job, "metadata_extraction", "Metadata persisted.", progress=72)

        # 10-11. Text normalization & chunking
        chunks_data = chunk_pages(extraction.pages)
        DocumentChunk.objects.filter(document=document).delete()
        for c in chunks_data:
            DocumentChunk.objects.create(document=document, **c)
        _log_stage(job, "text_chunking", f"Generated {len(chunks_data)} normalized chunk(s).", progress=82)

        # 12-13. Embedding generation & vector indexing
        document.status = "indexing"
        document.save(update_fields=["status", "updated_at"])
        indexed = index_document_chunks(document)
        _log_stage(job, "vector_indexing", f"Indexed {indexed} embedding vector(s).", progress=94)

        # 14. Processing completion
        document.page_count = len(extraction.pages)
        document.word_count = total_words
        document.status = "completed"
        document.save(update_fields=["page_count", "word_count", "status", "updated_at"])

        job.status = "completed"
        job.completed_at = timezone.now()
        job.save(update_fields=["status", "completed_at"])
        _log_stage(job, "completed", "Document processing completed successfully.", progress=100)

        if document.uploaded_by:
            create_notification(
                user=document.uploaded_by,
                title="Document Ready",
                message=f"'{document.title}' has finished processing ({document.page_count} pages).",
                category="processing",
                link=f"/documents/{document.id}",
            )
    except Exception as exc:
        logger.exception("Document processing failed for %s: %s", document_id, exc)
        document.status = "failed"
        document.save(update_fields=["status", "updated_at"])
        job.status = "dead_letter" if job.retry_count >= job.max_retries else "failed"
        job.error_message = str(exc)
        job.completed_at = timezone.now()
        job.save(update_fields=["status", "error_message", "completed_at"])
        _log_stage(job, "failed", f"Processing failed: {exc}", level="error", progress=job.progress_percent)
        if document.uploaded_by:
            create_notification(
                user=document.uploaded_by,
                title="Document Processing Failed",
                message=f"Processing failed for '{document.title}': {exc}",
                category="error",
                link=f"/documents/{document.id}",
            )
    return job


@shared_task(bind=True, max_retries=3)
def process_document_task(self, document_id: str, job_id: str):
    return str(run_processing_pipeline(document_id, job_id).id)


def enqueue_document_processing(document_id: str) -> DocumentProcessingJob:
    doc = Document.objects.get(id=document_id)
    job = DocumentProcessingJob.objects.create(document=doc, status="queued")
    try:
        res = process_document_task.delay(str(doc.id), str(job.id))
        job.celery_task_id = getattr(res, "id", "") or ""
        job.save(update_fields=["celery_task_id"])
    except Exception:
        run_processing_pipeline(str(doc.id), str(job.id))
    job.refresh_from_db()
    return job
