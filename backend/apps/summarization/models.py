"""Summary model supporting 12 summarization modes and hierarchical long-doc output."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class Summary(UUIDModel):
    MODE_CHOICES = [
        ("quick", "Quick Summary"),
        ("detailed", "Detailed Summary"),
        ("executive", "Executive Summary"),
        ("section_wise", "Section-wise Summary"),
        ("page_wise", "Page-wise Summary"),
        ("chapter_wise", "Chapter-wise Summary"),
        ("key_points", "Key Points"),
        ("findings", "Important Findings"),
        ("conclusions", "Conclusions"),
        ("action_items", "Action Items"),
        ("risks", "Risk Identification"),
        ("custom_length", "Custom Length"),
    ]

    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="summaries")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="summaries"
    )
    mode = models.CharField(max_length=32, choices=MODE_CHOICES, default="executive")
    target_word_count = models.PositiveIntegerField(null=True, blank=True)
    content = models.TextField()
    sections = models.JSONField(default=list, blank=True)
    source_references = models.JSONField(default=list, blank=True)
    provider = models.CharField(max_length=64, default="extractive_local")
    model_name = models.CharField(max_length=120, default="grounded-extractive-v1")

    class Meta:
        db_table = "summarization_summary"
        ordering = ["-created_at"]
