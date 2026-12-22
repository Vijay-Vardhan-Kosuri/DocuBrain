"""Tests for registering a user with an initial organization and workspace."""
import pytest
from django.urls import reverse

from apps.organizations.models import Organization
from apps.workspaces.models import Workspace


@pytest.mark.django_db
def test_register_with_organization_creates_org_and_workspace(api_client, seeded_roles):
    res = api_client.post(
        reverse("auth-register"),
        {
            "email": "founder@acme.test",
            "full_name": "Founder",
            "password": "ComplexPassword123!",
            "organization_name": "Acme Intelligence",
        },
        format="json",
    )
    assert res.status_code == 201
    org = Organization.objects.get(name="Acme Intelligence")
    assert Workspace.objects.filter(organization=org, name="Default Workspace").exists()
