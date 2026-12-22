"""Tests for Organization Admin permissions and boundaries."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_org_admin_can_manage_org_and_rbac_but_not_system_config(api_client, org_and_workspace):
    org, ws, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    assert api_client.get(reverse("organizations-list")).status_code == 200
    assert api_client.get(reverse("rbac-roles-list")).status_code == 200
    assert api_client.get(reverse("system-config-list")).status_code == 403
