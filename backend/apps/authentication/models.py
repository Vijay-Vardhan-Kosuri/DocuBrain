"""Models for email verification tokens and password reset tokens."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from common.models import UUIDModel


def default_verification_expiry():
    return timezone.now() + timedelta(hours=24)


def default_reset_expiry():
    return timezone.now() + timedelta(hours=2)


class EmailVerificationToken(UUIDModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="verification_tokens"
    )
    token = models.CharField(max_length=128, unique=True, db_index=True, default=secrets.token_urlsafe)
    expires_at = models.DateTimeField(default=default_verification_expiry)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "auth_email_verification_token"

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and self.expires_at > timezone.now()


class PasswordResetToken(UUIDModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token = models.CharField(max_length=128, unique=True, db_index=True, default=secrets.token_urlsafe)
    expires_at = models.DateTimeField(default=default_reset_expiry)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "auth_password_reset_token"

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and self.expires_at > timezone.now()
