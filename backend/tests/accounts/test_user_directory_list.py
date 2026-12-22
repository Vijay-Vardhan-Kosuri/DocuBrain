"""Tests for user directory listing scoped by RBAC."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role
from tests.factories import UserFactory


@pytest.mark.django_db
def test_super_admin_lists_all_users_viewer_forbidden(api_client, super_admin, org_and_workspace, seeded_roles):
    org, ws, _ = org_and_workspace
    viewer = create_user_with_role("viewer", org, ws, seeded_roles)
    UserFactory(email="extra@example.com")

    api_client.force_authenticate(user=viewer)
    assert api_client.get(reverse("users-list")).status_code == 403

    api_client.force_authenticate(user=super_admin)
    res = api_client.get(reverse("users-list"))
    assert res.status_code == 200
    assert res.data["count"] >= 3
