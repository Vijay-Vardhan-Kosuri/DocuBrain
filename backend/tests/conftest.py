"""Shared pytest fixtures for DocuBrain backend tests."""
import shutil
import tempfile
from pathlib import Path

import pytest
from rest_framework.test import APIClient

from apps.organizations.models import OrganizationMembership
from apps.rbac.models import Role, UserRole
from apps.rbac.services import ensure_default_roles_seeded
from apps.workspaces.models import WorkspaceMembership
from tests.factories import OrganizationFactory, UserFactory, WorkspaceFactory


@pytest.fixture(autouse=True)
def isolated_storage(settings):
    tmp_dir = tempfile.mkdtemp(prefix="docubrain_test_storage_")
    settings.LOCAL_STORAGE_ROOT = Path(tmp_dir)
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.AI_API_KEY = ""
    settings.DEBUG = True
    yield Path(tmp_dir)
    shutil.rmtree(tmp_dir, ignore_errors=True)


@pytest.fixture
def seeded_roles(db):
    ensure_default_roles_seeded()
    return {r.slug: r for r in Role.objects.all()}


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def super_admin(db, seeded_roles):
    return UserFactory(email="superadmin@docubrain.test", is_super_admin=True, is_superuser=True)


@pytest.fixture
def org_and_workspace(db, seeded_roles):
    owner = UserFactory(email="orgowner@docubrain.test")
    org = OrganizationFactory(owner=owner, name="Acme Corp")
    ws = WorkspaceFactory(organization=org, created_by=owner, name="Legal Docs")
    UserRole.objects.create(user=owner, role=seeded_roles["organization_admin"], organization=org)
    return org, ws, owner


def create_user_with_role(role_slug: str, org, workspace, seeded_roles, email_prefix: str = "member"):
    user = UserFactory(email=f"{email_prefix}_{role_slug}@docubrain.test")
    OrganizationMembership.objects.get_or_create(organization=org, user=user)
    WorkspaceMembership.objects.get_or_create(workspace=workspace, user=user)
    UserRole.objects.create(
        user=user, role=seeded_roles[role_slug], organization=org, workspace=workspace
    )
    return user
