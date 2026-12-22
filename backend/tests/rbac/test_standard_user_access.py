"""Tests for Standard User permissions."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role
from tests.factories import make_uploaded_file


@pytest.mark.django_db
def test_standard_user_can_upload_and_query_cannot_manage_users(api_client, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    std = create_user_with_role("standard_user", org, ws, seeded_roles)
    api_client.force_authenticate(user=std)

    up = api_client.post(
        reverse("documents-list"),
        {"workspace": str(ws.id), "file": make_uploaded_file("std.txt", b"Standard user doc")},
        format="multipart",
    )
    assert up.status_code == 201
    assert api_client.get(reverse("users-list")).status_code == 403
