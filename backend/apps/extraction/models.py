"""ExtractionJob, ExtractedTable, and ExtractedField models."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class ExtractionJob(UUIDModel):
    """Represents a structured data and table extraction run on a document."""

    STATUS_CHOICES = [("completed", "Completed"), ("failed", "Failed")]

    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="extraction_jobs"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="extraction_jobs"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="completed")
    custom_fields_requested = models.JSONField(default=list, blank=True)
    error_message = models.TextField(blank=True, default="")
    table_count = models.PositiveIntegerField(default=0)
    field_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "extraction_job"
        ordering = ["-created_at"]


class ExtractedTable(UUIDModel):
    """Table extracted from a document page."""

    job = models.ForeignKey(ExtractionJob, on_delete=models.CASCADE, related_name="tables")
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="extracted_tables")
    page_number = models.PositiveIntegerField(default=1)
    table_index = models.PositiveIntegerField(default=0)
    headers = models.JSONField(default=list)
    rows = models.JSONField(default=list)
    row_count = models.PositiveIntegerField(default=0)
    column_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "extraction_table"
        ordering = ["page_number", "table_index"]


class ExtractedField(UUIDModel):
    """Structured entity or custom field extracted with page-level traceability."""

    job = models.ForeignKey(ExtractionJob, on_delete=models.CASCADE, related_name="fields")
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="extracted_fields")
    field_type = models.CharField(max_length=64, db_index=True)
    field_name = models.CharField(max_length=120)
    value = models.TextField()
    page_number = models.PositiveIntegerField(default=1)
    source_excerpt = models.TextField(blank=True, default="")
    confidence = models.FloatField(default=0.85)
    is_validated = models.BooleanField(default=False)

    class Meta:
        db_table = "extraction_field"
        ordering = ["page_number", "field_type"]
