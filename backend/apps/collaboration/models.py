"""DocumentShare, DocumentComment, and DocumentAnnotation models."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class DocumentShare(UUIDModel):
    PERMISSION_CHOICES = [("view", "View"), ("edit", "Edit")]

    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="shares")
    shared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shares_created"
    )
    shared_with_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shared_documents"
    )
    permission = models.CharField(max_length=16, choices=PERMISSION_CHOICES, default="view")
    is_revoked = models.BooleanField(default=False, db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "collaboration_document_share"
        unique_together = [("document", "shared_with_user")]
        ordering = ["-created_at"]


class DocumentComment(UUIDModel):
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="document_comments"
    )
    content = models.TextField()
    is_internal_note = models.BooleanField(default=False)
    page_number = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        db_table = "collaboration_document_comment"
        ordering = ["-created_at"]


class DocumentAnnotation(UUIDModel):
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="annotations")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="document_annotations"
    )
    page_number = models.PositiveIntegerField(default=1)
    selected_text = models.TextField(blank=True, default="")
    note = models.TextField()
    highlight_color = models.CharField(max_length=16, default="#fef08a")

    class Meta:
        db_table = "collaboration_document_annotation"
        ordering = ["page_number", "-created_at"]
