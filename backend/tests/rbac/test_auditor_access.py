"""Tests for Auditor role access to audit logs and analytics."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role
from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_auditor_can_view_audit_logs_and_analytics_cannot_upload(api_client, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    auditor = create_user_with_role("auditor", org, ws, seeded_roles)
    api_client.force_authenticate(user=auditor)

    assert api_client.get(reverse("audit-logs")).status_code == 200
    assert api_client.get(reverse("analytics-admin")).status_code == 200
    assert (
        api_client.post(
            reverse("documents-list"),
            {"workspace": str(ws.id), "file": make_uploaded_file()},
            format="multipart",
        ).status_code
        == 403
    )
