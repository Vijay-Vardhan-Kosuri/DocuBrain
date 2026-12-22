"""WebSocket URL routing for real-time document processing and notifications."""
from django.urls import re_path

from apps.document_processing.consumers import ProcessingStatusConsumer
from apps.notifications.consumers import NotificationConsumer

websocket_urlpatterns = [
    re_path(r"ws/processing/(?P<workspace_id>[0-9a-f-]+)/$", ProcessingStatusConsumer.as_asgi()),
    re_path(r"ws/notifications/$", NotificationConsumer.as_asgi()),
]
