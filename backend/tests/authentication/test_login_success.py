"""Tests for successful JWT login and session creation."""
import pytest
from django.urls import reverse

from apps.accounts.models import LoginHistory, UserSession
from tests.factories import UserFactory


@pytest.mark.django_db
def test_login_success_issues_tokens_and_records_session(api_client):
    user = UserFactory(email="login@example.com", password="ComplexPassword123!", is_email_verified=True)
    res = api_client.post(
        reverse("auth-login"),
        {"email": "login@example.com", "password": "ComplexPassword123!"},
        format="json",
    )
    assert res.status_code == 200
    assert "access" in res.data
    assert "refresh" in res.data
    assert UserSession.objects.filter(user=user, is_active=True).count() == 1
    assert LoginHistory.objects.filter(user=user, succeeded=True).count() == 1
