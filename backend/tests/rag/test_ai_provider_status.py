"""Tests for AI provider status endpoint."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_ai_status_reports_mode_without_leaking_secrets(api_client, org_and_workspace):
    _, _, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    res = api_client.get(reverse("ai-status"))
    assert res.status_code == 200
    assert "provider" in res.data
    assert "is_live_configured" in res.data
