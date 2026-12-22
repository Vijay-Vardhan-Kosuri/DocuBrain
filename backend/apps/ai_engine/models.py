"""AIProviderConfiguration and AIUsageRecord models."""
from django.conf import settings
from django.db import models

from common.models import UUIDModel


class AIProviderConfiguration(UUIDModel):
    """Configurable AI provider settings (per-organization or global)."""

    PROVIDER_CHOICES = [
        ("openai", "OpenAI"),
        ("anthropic", "Anthropic"),
        ("gemini", "Google Gemini"),
        ("ollama", "Ollama (Local)"),
        ("custom", "OpenAI-Compatible Custom"),
    ]

    name = models.CharField(max_length=120)
    provider = models.CharField(max_length=32, choices=PROVIDER_CHOICES, default="openai")
    model_name = models.CharField(max_length=120, default="gpt-4o-mini")
    embedding_model = models.CharField(max_length=120, default="text-embedding-3-small")
    api_endpoint = models.URLField(blank=True, default="")
    api_key_encrypted = models.CharField(max_length=512, blank=True, default="")
    max_tokens = models.PositiveIntegerField(default=2048)
    temperature = models.FloatField(default=0.2)
    timeout_seconds = models.PositiveIntegerField(default=60)
    max_retries = models.PositiveIntegerField(default=2)
    is_active = models.BooleanField(default=True)
    organization = models.ForeignKey(
        "organizations.Organization",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="ai_configs",
    )

    class Meta:
        db_table = "ai_provider_configuration"
        ordering = ["-is_active", "-created_at"]


class AIUsageRecord(UUIDModel):
    """Tracks token consumption and latency for AI operations."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="ai_usage_records"
    )
    organization = models.ForeignKey(
        "organizations.Organization", null=True, blank=True, on_delete=models.CASCADE, related_name="ai_usage"
    )
    operation = models.CharField(max_length=64, db_index=True)
    provider = models.CharField(max_length=32)
    model_name = models.CharField(max_length=120)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    succeeded = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, default="")

    class Meta:
        db_table = "ai_usage_record"
        ordering = ["-created_at"]
