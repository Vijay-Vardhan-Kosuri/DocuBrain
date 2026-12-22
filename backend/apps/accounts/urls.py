"""URL routing for accounts app."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import (
    ActiveSessionsView,
    AvatarUploadView,
    LoginHistoryListView,
    MeView,
    RevokeSessionView,
    UserManagementViewSet,
)

router = DefaultRouter()
router.register("users", UserManagementViewSet, basename="users")

urlpatterns = [
    path("me/", MeView.as_view(), name="accounts-me"),
    path("me/avatar/", AvatarUploadView.as_view(), name="accounts-avatar"),
    path("sessions/", ActiveSessionsView.as_view(), name="accounts-sessions"),
    path("sessions/<uuid:session_id>/revoke/", RevokeSessionView.as_view(), name="accounts-session-revoke"),
    path("login-history/", LoginHistoryListView.as_view(), name="accounts-login-history"),
    path("", include(router.urls)),
]
