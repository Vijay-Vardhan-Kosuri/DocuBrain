"""Tests for listing and marking notifications as read."""
import pytest
from django.urls import reverse

from apps.notifications.services import create_notification
from tests.factories import UserFactory


@pytest.mark.django_db
def test_notifications_unread_count_and_mark_read(api_client):
    user = UserFactory(email="notif@example.com")
    n = create_notification(user=user, title="Ready", message="Document ready", category="processing")
    api_client.force_authenticate(user=user)

    cnt = api_client.get(reverse("notifications-unread-count"))
    assert cnt.data["unread_count"] == 1

    api_client.post(reverse("notifications-mark-read", args=[n.id]))
    cnt2 = api_client.get(reverse("notifications-unread-count"))
    assert cnt2.data["unread_count"] == 0
