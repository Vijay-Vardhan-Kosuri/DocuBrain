"""Document, DocumentVersion, DocumentMetadata, DocumentPage, DocumentChunk, and DocumentTag models."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class DocumentTag(UUIDModel):
    """Reusable tag scoped to an organization."""

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="document_tags"
    )
    name = models.CharField(max_length=64)
    color = models.CharField(max_length=16, default="#2563eb")

    class Meta:
        db_table = "documents_tag"
        unique_together = [("organization", "name")]
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Document(UUIDModel):
    """Core document entity with tenant isolation, status tracking, and soft delete."""

    STATUS_CHOICES = [
        ("uploaded", "Uploaded"),
        ("queued", "Queued"),
        ("processing", "Processing"),
        ("ocr_required", "OCR Required"),
        ("indexing", "Indexing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("reprocessing", "Reprocessing"),
    ]

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="documents"
    )
    workspace = models.ForeignKey(
        "workspaces.Workspace", on_delete=models.CASCADE, related_name="documents"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="uploaded_documents"
    )
    title = models.CharField(max_length=255)
    original_filename = models.CharField(max_length=255)
    stored_filename = models.CharField(max_length=512)
    file_type = models.CharField(max_length=20, db_index=True)
    mime_type = models.CharField(max_length=120, blank=True, default="application/octet-stream")
    file_size = models.BigIntegerField(default=0)
    checksum_sha256 = models.CharField(max_length=64, db_index=True)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="uploaded", db_index=True)
    category = models.CharField(max_length=100, blank=True, default="General", db_index=True)
    page_count = models.PositiveIntegerField(default=0)
    word_count = models.PositiveIntegerField(default=0)
    current_version = models.PositiveIntegerField(default=1)
    tags = models.ManyToManyField(DocumentTag, blank=True, related_name="documents")
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="deleted_documents",
    )
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    access_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "documents_document"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "workspace", "is_deleted"]),
            models.Index(fields=["workspace", "status"]),
            models.Index(fields=["checksum_sha256", "workspace"]),
        ]

    def __str__(self) -> str:
        return self.title or self.original_filename


class DocumentVersion(UUIDModel):
    """Immutable version history for a document."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    stored_filename = models.CharField(max_length=512)
    file_size = models.BigIntegerField(default=0)
    checksum_sha256 = models.CharField(max_length=64)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="document_versions"
    )
    change_note = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "documents_version"
        unique_together = [("document", "version_number")]
        ordering = ["-version_number"]


class DocumentMetadata(UUIDModel):
    """Extracted document-level metadata (author, title, language, custom fields)."""

    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name="metadata")
    author = models.CharField(max_length=255, blank=True, default="")
    subject = models.CharField(max_length=255, blank=True, default="")
    language = models.CharField(max_length=32, blank=True, default="en")
    creator_tool = models.CharField(max_length=255, blank=True, default="")
    raw_metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "documents_metadata"


class DocumentPage(UUIDModel):
    """Extracted text and layout metadata per document page."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="pages")
    page_number = models.PositiveIntegerField(db_index=True)
    text_content = models.TextField(blank=True, default="")
    heading = models.CharField(max_length=255, blank=True, default="")
    used_ocr = models.BooleanField(default=False)
    word_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "documents_page"
        unique_together = [("document", "page_number")]
        ordering = ["page_number"]


class DocumentChunk(UUIDModel):
    """Normalized text chunk used for RAG retrieval and semantic search."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="chunks")
    page_number = models.PositiveIntegerField(default=1, db_index=True)
    chunk_index = models.PositiveIntegerField()
    section_heading = models.CharField(max_length=255, blank=True, default="")
    content = models.TextField()
    token_estimate = models.PositiveIntegerField(default=0)
    char_start = models.PositiveIntegerField(default=0)
    char_end = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "documents_chunk"
        unique_together = [("document", "chunk_index")]
        ordering = ["chunk_index"]
