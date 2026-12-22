"""Notification and NotificationPreference models."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class Notification(UUIDModel):
    CATEGORY_CHOICES = [
        ("processing", "Document Processing"),
        ("ai", "AI Task"),
        ("workspace", "Workspace"),
        ("collaboration", "Collaboration"),
        ("security", "Security"),
        ("error", "Error"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="processing")
    link = models.CharField(max_length=255, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "notifications_notification"
        ordering = ["-created_at"]


class NotificationPreference(UUIDModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_preferences"
    )
    email_on_processing = models.BooleanField(default=True)
    email_on_share = models.BooleanField(default=True)
    email_on_security = models.BooleanField(default=True)
    in_app_enabled = models.BooleanField(default=True)

    class Meta:
        db_table = "notifications_preference"
