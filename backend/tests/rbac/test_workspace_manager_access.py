"""Tests for Workspace Manager permissions."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role


@pytest.mark.django_db
def test_workspace_manager_can_manage_workspaces_not_audit(api_client, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    wm = create_user_with_role("workspace_manager", org, ws, seeded_roles)
    api_client.force_authenticate(user=wm)
    assert api_client.get(reverse("workspaces-list")).status_code == 200
    assert api_client.get(reverse("audit-logs")).status_code == 403
