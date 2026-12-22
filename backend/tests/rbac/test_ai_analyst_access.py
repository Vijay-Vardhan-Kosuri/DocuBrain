"""Tests for AI Analyst permissions."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role


@pytest.mark.django_db
def test_ai_analyst_can_query_rag_and_view_docs_cannot_delete(api_client, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    analyst = create_user_with_role("ai_analyst", org, ws, seeded_roles)
    api_client.force_authenticate(user=analyst)
    assert api_client.get(reverse("conversations-list")).status_code == 200
    assert api_client.get(reverse("documents-list")).status_code == 200
    assert api_client.post(reverse("workspaces-list"), {"name": "Blocked"}).status_code == 403
