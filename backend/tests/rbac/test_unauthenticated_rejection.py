"""Tests that unauthenticated requests are rejected across protected endpoints."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_unauthenticated_requests_return_401(api_client):
    endpoints = [
        reverse("accounts-me"),
        reverse("organizations-list"),
        reverse("workspaces-list"),
        reverse("documents-list"),
        reverse("conversations-list"),
        reverse("audit-logs"),
    ]
    for url in endpoints:
        assert api_client.get(url).status_code == 401
