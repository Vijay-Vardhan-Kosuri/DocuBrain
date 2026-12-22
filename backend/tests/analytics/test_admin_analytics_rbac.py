"""Tests for admin analytics RBAC protection."""
import pytest
from django.urls import reverse

from tests.conftest import create_user_with_role


@pytest.mark.django_db
def test_admin_analytics_allowed_for_org_admin_blocked_for_standard_user(api_client, org_and_workspace, seeded_roles):
    org, ws, owner = org_and_workspace
    std = create_user_with_role("standard_user", org, ws, seeded_roles)

    api_client.force_authenticate(user=std)
    assert api_client.get(reverse("analytics-admin")).status_code == 403

    api_client.force_authenticate(user=owner)
    assert api_client.get(reverse("analytics-admin")).status_code == 200
