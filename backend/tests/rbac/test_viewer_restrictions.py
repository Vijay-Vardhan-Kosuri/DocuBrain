"""Tests for Viewer read-only restrictions."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role
from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_viewer_is_read_only_and_cannot_upload_or_run_ai(api_client, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    viewer = create_user_with_role("viewer", org, ws, seeded_roles)
    api_client.force_authenticate(user=viewer)

    assert api_client.get(reverse("documents-list")).status_code == 200
    assert (
        api_client.post(
            reverse("documents-list"),
            {"workspace": str(ws.id), "file": make_uploaded_file()},
            format="multipart",
        ).status_code
        == 403
    )
    assert api_client.post(reverse("rag-query"), {"question": "Test?"}, format="json").status_code == 403
