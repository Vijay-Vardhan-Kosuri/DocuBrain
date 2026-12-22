"""Tests for listing active user sessions."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import UserSession
from tests.factories import UserFactory


@pytest.mark.django_db
def test_list_active_sessions_only_returns_own_active(api_client):
    user = UserFactory(email="sess@example.com")
    other = UserFactory(email="other_sess@example.com")
    UserSession.objects.create(
        user=user, token_jti="jti-1", is_active=True, expires_at=timezone.now() + timedelta(days=1)
    )
    UserSession.objects.create(
        user=user, token_jti="jti-2", is_active=False, expires_at=timezone.now() + timedelta(days=1)
    )
    UserSession.objects.create(
        user=other, token_jti="jti-3", is_active=True, expires_at=timezone.now() + timedelta(days=1)
    )

    api_client.force_authenticate(user=user)
    res = api_client.get(reverse("accounts-sessions"))
    assert res.status_code == 200
    assert len(res.data["results"]) == 1
