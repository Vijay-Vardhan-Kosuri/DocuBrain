"""Models for tracking asynchronous document processing jobs and stage logs."""
from django.db import models

from common.models import UUIDModel


class DocumentProcessingJob(UUIDModel):
    """Represents one execution of the 14-stage document processing pipeline."""

    STATUS_CHOICES = [
        ("queued", "Queued"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("dead_letter", "Dead Letter"),
    ]

    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="processing_jobs"
    )
    celery_task_id = models.CharField(max_length=128, blank=True, default="")
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="queued", db_index=True)
    current_stage = models.CharField(max_length=64, default="file_validation")
    progress_percent = models.PositiveIntegerField(default=0)
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)
    error_message = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "processing_job"
        ordering = ["-created_at"]


class DocumentProcessingLog(UUIDModel):
    """Per-stage log entry for a DocumentProcessingJob."""

    LEVEL_CHOICES = [("info", "Info"), ("warning", "Warning"), ("error", "Error")]

    job = models.ForeignKey(
        DocumentProcessingJob, on_delete=models.CASCADE, related_name="logs"
    )
    stage = models.CharField(max_length=64)
    level = models.CharField(max_length=16, choices=LEVEL_CHOICES, default="info")
    message = models.TextField()

    class Meta:
        db_table = "processing_log"
        ordering = ["created_at"]
