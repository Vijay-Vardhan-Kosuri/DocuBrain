"""Tests for Super Admin unrestricted global access."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_super_admin_can_access_admin_config_and_rbac(api_client, super_admin):
    api_client.force_authenticate(user=super_admin)
    assert api_client.get(reverse("rbac-roles-list")).status_code == 200
    assert api_client.get(reverse("system-config-list")).status_code == 200
    assert api_client.get(reverse("audit-logs")).status_code == 200
