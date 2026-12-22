"""Tests for RBAC permission inheritance via parent_role."""
import pytest

from apps.rbac.models import Permission, Role, RolePermission
from apps.rbac.services import get_role_effective_permissions


@pytest.mark.django_db
def test_child_role_inherits_parent_role_permissions(seeded_roles):
    parent = seeded_roles["viewer"]
    child = Role.objects.create(name="Senior Viewer", slug="senior_viewer", parent_role=parent)
    extra_perm = Permission.objects.get(code="ai.summarize")
    RolePermission.objects.create(role=child, permission=extra_perm)

    effective = get_role_effective_permissions(child)
    assert "documents.view" in effective
    assert "ai.summarize" in effective
