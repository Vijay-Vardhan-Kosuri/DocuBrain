"""Tests for JWT token refresh endpoint."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_token_refresh_returns_new_access_token(api_client):
    UserFactory(email="refresh@example.com", password="ComplexPassword123!", is_email_verified=True)
    login = api_client.post(
        reverse("auth-login"),
        {"email": "refresh@example.com", "password": "ComplexPassword123!"},
        format="json",
    )
    res = api_client.post(
        reverse("auth-token-refresh"), {"refresh": login.data["refresh"]}, format="json"
    )
    assert res.status_code == 200
    assert "access" in res.data
