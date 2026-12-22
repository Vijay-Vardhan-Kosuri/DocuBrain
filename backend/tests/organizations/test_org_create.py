"""Tests for organization creation."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_create_organization_assigns_owner_membership(api_client, super_admin):
    api_client.force_authenticate(user=super_admin)
    res = api_client.post(
        reverse("organizations-list"),
        {"name": "NovaTech AI", "industry": "Technology"},
        format="json",
    )
    assert res.status_code == 201
    assert res.data["slug"] == "novatech-ai"
    assert res.data["member_count"] == 1
