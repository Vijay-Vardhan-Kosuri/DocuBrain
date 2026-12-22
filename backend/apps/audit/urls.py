"""Read-only Audit Log API protected by RBAC `audit.view` permission."""
from django.urls import path
from rest_framework import generics, permissions, serializers

from apps.audit.models import AuditLog
from permissions.base import HasRBACPermission


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "organization",
            "action",
            "resource_type",
            "resource_id",
            "ip_address",
            "metadata",
            "created_at",
        ]


class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "audit.view"
    filterset_fields = ["action", "resource_type", "organization"]
    search_fields = ["actor_email", "action", "resource_type", "resource_id"]

    def get_queryset(self):
        user = self.request.user
        if user.is_super_admin:
            return AuditLog.objects.all()
        org_ids = user.organization_memberships.values_list("organization_id", flat=True)
        return AuditLog.objects.filter(organization_id__in=org_ids)


urlpatterns = [path("", AuditLogListView.as_view(), name="audit-logs")]
