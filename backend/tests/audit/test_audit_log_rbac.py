"""Tests for audit log RBAC isolation."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role


@pytest.mark.django_db
def test_standard_user_cannot_view_audit_logs_auditor_can(api_client, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    std = create_user_with_role("standard_user", org, ws, seeded_roles)
    auditor = create_user_with_role("auditor", org, ws, seeded_roles)

    api_client.force_authenticate(user=std)
    assert api_client.get(reverse("audit-logs")).status_code == 403

    api_client.force_authenticate(user=auditor)
    assert api_client.get(reverse("audit-logs")).status_code == 200
