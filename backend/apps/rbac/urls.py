"""URL routing for RBAC endpoints."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.rbac.views import (
    PermissionViewSet,
    RoleAssignmentHistoryListView,
    RoleViewSet,
    UserRoleViewSet,
)

router = DefaultRouter()
router.register("permissions", PermissionViewSet, basename="rbac-permissions")
router.register("roles", RoleViewSet, basename="rbac-roles")
router.register("assignments", UserRoleViewSet, basename="rbac-assignments")

urlpatterns = [
    path("history/", RoleAssignmentHistoryListView.as_view(), name="rbac-history"),
    path("", include(router.urls)),
]
