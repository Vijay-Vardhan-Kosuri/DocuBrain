"""Tests for system health check and Super Admin system configuration."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_health_check_and_system_config(api_client, super_admin):
    health = api_client.get(reverse("health-check"))
    assert health.status_code == 200
    assert health.data["status"] == "healthy"

    api_client.force_authenticate(user=super_admin)
    cfg = api_client.post(
        reverse("system-config-list"),
        {"key": "max_concurrent_jobs", "value": "8", "description": "Worker limit"},
        format="json",
    )
    assert cfg.status_code == 201
