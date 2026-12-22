"""Tests for user registration endpoint."""
import pytest
from django.urls import reverse

from apps.accounts.models import User


@pytest.mark.django_db
def test_register_standard_user_success(api_client, seeded_roles):
    res = api_client.post(
        reverse("auth-register"),
        {
            "email": "alice@example.com",
            "full_name": "Alice Smith",
            "password": "ComplexPassword123!",
        },
        format="json",
    )
    assert res.status_code == 201
    user = User.objects.get(email="alice@example.com")
    assert user.is_email_verified is False
    assert "verification_token" in res.data


@pytest.mark.django_db
def test_register_duplicate_email_rejected(api_client, seeded_roles):
    api_client.post(
        reverse("auth-register"),
        {"email": "dup@example.com", "full_name": "Dup", "password": "ComplexPassword123!"},
        format="json",
    )
    res = api_client.post(
        reverse("auth-register"),
        {"email": "dup@example.com", "full_name": "Dup 2", "password": "ComplexPassword123!"},
        format="json",
    )
    assert res.status_code == 400
