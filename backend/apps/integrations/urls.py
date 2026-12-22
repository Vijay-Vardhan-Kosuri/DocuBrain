"""WebhookIntegration model and CRUD API."""
from django.db import models
from django.urls import include, path
from rest_framework import permissions, serializers, viewsets
from rest_framework.routers import DefaultRouter

from common.models import UUIDModel
from permissions.base import HasRBACPermission


class WebhookIntegration(UUIDModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="webhooks"
    )
    name = models.CharField(max_length=120)
    target_url = models.URLField()
    event_types = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "integrations_webhook"


class WebhookSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookIntegration
        fields = ["id", "organization", "name", "target_url", "event_types", "is_active", "created_at"]


class WebhookViewSet(viewsets.ModelViewSet):
    serializer_class = WebhookSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "organizations.manage"

    def get_queryset(self):
        if self.request.user.is_super_admin:
            return WebhookIntegration.objects.all()
        org_ids = self.request.user.organization_memberships.values_list("organization_id", flat=True)
        return WebhookIntegration.objects.filter(organization_id__in=org_ids)


router = DefaultRouter()
router.register("webhooks", WebhookViewSet, basename="webhooks")
urlpatterns = [path("", include(router.urls))]
