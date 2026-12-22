"""SystemConfiguration model for global runtime settings."""
from django.db import models

from common.models import UUIDModel


class SystemConfiguration(UUIDModel):
    key = models.CharField(max_length=120, unique=True, db_index=True)
    value = models.TextField()
    description = models.CharField(max_length=255, blank=True, default="")
    is_sensitive = models.BooleanField(default=False)

    class Meta:
        db_table = "administration_system_config"
        ordering = ["key"]
