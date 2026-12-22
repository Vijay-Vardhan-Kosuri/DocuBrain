"""SearchHistory model tracking user queries."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class SearchHistory(UUIDModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="search_history"
    )
    query = models.CharField(max_length=500)
    search_mode = models.CharField(max_length=32, default="hybrid")
    result_count = models.PositiveIntegerField(default=0)
    filters = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "search_history"
        ordering = ["-created_at"]
