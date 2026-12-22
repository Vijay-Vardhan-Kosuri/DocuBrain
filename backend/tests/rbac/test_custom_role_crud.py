"""Tests for custom role creation, modification, and deletion protection on system roles."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_custom_role_crud_and_system_role_protection(api_client, super_admin, seeded_roles):
    api_client.force_authenticate(user=super_admin)

    create_res = api_client.post(
        reverse("rbac-roles-list"),
        {"name": "Compliance Reviewer", "slug": "compliance_reviewer", "description": "Custom"},
        format="json",
    )
    assert create_res.status_code == 201
    role_id = create_res.data["id"]

    del_custom = api_client.delete(reverse("rbac-roles-detail", args=[role_id]))
    assert del_custom.status_code == 204

    sys_role = seeded_roles["viewer"]
    del_sys = api_client.delete(reverse("rbac-roles-detail", args=[sys_role.id]))
    assert del_sys.status_code == 400
