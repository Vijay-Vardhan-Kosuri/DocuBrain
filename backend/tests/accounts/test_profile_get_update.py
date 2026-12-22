"""Tests for retrieving and updating current user profile."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_me_get_and_patch_updates_profile(api_client):
    user = UserFactory(email="me@example.com", full_name="Original Name")
    api_client.force_authenticate(user=user)

    get_res = api_client.get(reverse("accounts-me"))
    assert get_res.status_code == 200
    assert get_res.data["email"] == "me@example.com"

    patch_res = api_client.patch(
        reverse("accounts-me"),
        {"full_name": "Updated Name", "job_title": "Lead Analyst", "department": "Legal"},
        format="json",
    )
    assert patch_res.status_code == 200
    assert patch_res.data["full_name"] == "Updated Name"
    assert patch_res.data["profile"]["job_title"] == "Lead Analyst"
