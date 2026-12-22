"""Tests for resending email verification tokens."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_resend_verification_returns_token_for_unverified(api_client):
    UserFactory(email="unverified@example.com", is_email_verified=False)
    res = api_client.post(
        reverse("auth-resend-verification"), {"email": "unverified@example.com"}, format="json"
    )
    assert res.status_code == 200
    assert res.data["status"] == "sent"
    assert "verification_token" in res.data
