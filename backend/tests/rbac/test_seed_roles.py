"""Tests for RBAC seeding of all 8 required roles."""
import pytest

from apps.rbac.models import Role


@pytest.mark.django_db
def test_all_eight_required_roles_are_seeded(seeded_roles):
    expected_slugs = {
        "super_admin",
        "organization_admin",
        "workspace_manager",
        "document_manager",
        "ai_analyst",
        "standard_user",
        "viewer",
        "auditor",
    }
    assert expected_slugs.issubset(set(Role.objects.values_list("slug", flat=True)))
