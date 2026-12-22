"""Tests for revoking an active session."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import UserSession
from tests.factories import UserFactory


@pytest.mark.django_db
def test_revoke_session_marks_inactive(api_client):
    user = UserFactory(email="rev@example.com")
    sess = UserSession.objects.create(
        user=user, token_jti="jti-rev", is_active=True, expires_at=timezone.now() + timedelta(days=1)
    )
    api_client.force_authenticate(user=user)
    res = api_client.post(reverse("accounts-session-revoke", args=[sess.id]))
    assert res.status_code == 200
    sess.refresh_from_db()
    assert sess.is_active is False
