"""Tests for workspace creation."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_create_workspace_in_organization(api_client, org_and_workspace):
    org, _, owner = org_and_workspace
    api_client.force_authenticate(user=owner)
    res = api_client.post(
        reverse("workspaces-list"),
        {"organization": str(org.id), "name": "Finance Team", "description": "Q4 Reports"},
        format="json",
    )
    assert res.status_code == 201
    assert res.data["name"] == "Finance Team"
