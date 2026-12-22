"""System administration views: HealthCheck, SystemConfiguration, and diagnostics."""
from django.conf import settings
from django.db import connection
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.administration.models import SystemConfiguration
from apps.audit.services import log_audit_event
from apps.storage.services import get_storage_backend
from permissions.base import HasRBACPermission


class HealthCheckView(APIView):
    """Public health check verifying database and storage connectivity."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        db_ok = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            db_ok = True
        except Exception:
            db_ok = False

        storage_ok = False
        try:
            get_storage_backend()
            storage_ok = True
        except Exception:
            storage_ok = False

        overall = "healthy" if (db_ok and storage_ok) else "degraded"
        code = status.HTTP_200_OK if overall == "healthy" else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(
            {
                "status": overall,
                "services": {
                    "database": "up" if db_ok else "down",
                    "storage": "up" if storage_ok else "down",
                    "ai_provider": getattr(settings, "AI_PROVIDER", "openai"),
                    "ai_live_configured": bool(getattr(settings, "AI_API_KEY", "")),
                },
            },
            status=code,
        )


class SystemConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemConfiguration
        fields = ["id", "key", "value", "description", "is_sensitive", "updated_at"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.is_sensitive:
            data["value"] = "***REDACTED***"
        return data


class SystemConfigurationViewSet(viewsets.ModelViewSet):
    queryset = SystemConfiguration.objects.all()
    serializer_class = SystemConfigurationSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "system.configure"
    lookup_field = "key"

    def perform_create(self, serializer):
        cfg = serializer.save()
        log_audit_event(
            user=self.request.user,
            action="system.config_created",
            resource_type="SystemConfiguration",
            resource_id=cfg.key,
        )

    def perform_update(self, serializer):
        cfg = serializer.save()
        log_audit_event(
            user=self.request.user,
            action="system.config_updated",
            resource_type="SystemConfiguration",
            resource_id=cfg.key,
        )
