"""Tests for user login history endpoint."""
import pytest
from django.urls import reverse

from apps.accounts.models import LoginHistory
from tests.factories import UserFactory


@pytest.mark.django_db
def test_login_history_returns_user_entries(api_client):
    user = UserFactory(email="hist@example.com")
    LoginHistory.objects.create(user=user, email_attempted=user.email, succeeded=True)
    api_client.force_authenticate(user=user)
    res = api_client.get(reverse("accounts-login-history"))
    assert res.status_code == 200
    assert len(res.data["results"]) == 1
