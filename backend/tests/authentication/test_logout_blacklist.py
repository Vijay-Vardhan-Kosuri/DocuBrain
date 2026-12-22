"""Tests for logout and refresh token blacklisting."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_logout_blacklists_refresh_token(api_client):
    UserFactory(email="logout@example.com", password="ComplexPassword123!", is_email_verified=True)
    login = api_client.post(
        reverse("auth-login"),
        {"email": "logout@example.com", "password": "ComplexPassword123!"},
        format="json",
    )
    access = login.data["access"]
    refresh = login.data["refresh"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    res = api_client.post(reverse("auth-logout"), {"refresh": refresh}, format="json")
    assert res.status_code == 200

    # Reusing blacklisted refresh token must fail
    refresh_res = api_client.post(reverse("auth-token-refresh"), {"refresh": refresh}, format="json")
    assert refresh_res.status_code == 401
