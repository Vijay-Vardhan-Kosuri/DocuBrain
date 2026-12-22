"""Tests for notification preferences."""
import pytest
from django.urls import reverse

from tests.factories import UserFactory


@pytest.mark.django_db
def test_update_notification_preferences(api_client):
    user = UserFactory(email="prefs@example.com")
    api_client.force_authenticate(user=user)
    res = api_client.patch(
        reverse("notification-preferences"),
        {"email_on_processing": False, "email_on_share": True},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["email_on_processing"] is False
