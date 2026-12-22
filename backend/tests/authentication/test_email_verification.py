"""Tests for email verification flow."""
import pytest
from django.urls import reverse

from apps.accounts.models import User


@pytest.mark.django_db
def test_email_verification_activates_login(api_client, seeded_roles):
    reg = api_client.post(
        reverse("auth-register"),
        {"email": "verify@example.com", "full_name": "Verify Me", "password": "ComplexPassword123!"},
        format="json",
    )
    token = reg.data["verification_token"]
    res = api_client.post(reverse("auth-verify-email"), {"token": token}, format="json")
    assert res.status_code == 200
    assert User.objects.get(email="verify@example.com").is_email_verified is True


@pytest.mark.django_db
def test_invalid_verification_token_rejected(api_client):
    res = api_client.post(reverse("auth-verify-email"), {"token": "invalid-token"}, format="json")
    assert res.status_code == 400
