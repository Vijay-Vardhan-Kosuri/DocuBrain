"""Views and URLs for AI engine status and provider configuration."""
from django.urls import include, path
from rest_framework import permissions, serializers, viewsets
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter
from rest_framework.views import APIView

from apps.ai_engine.models import AIProviderConfiguration, AIUsageRecord
from apps.ai_engine.services import get_active_ai_config
from permissions.base import HasRBACPermission


class AIProviderConfigSerializer(serializers.ModelSerializer):
    has_api_key = serializers.SerializerMethodField()

    class Meta:
        model = AIProviderConfiguration
        fields = [
            "id",
            "name",
            "provider",
            "model_name",
            "embedding_model",
            "api_endpoint",
            "api_key_encrypted",
            "has_api_key",
            "max_tokens",
            "temperature",
            "timeout_seconds",
            "max_retries",
            "is_active",
            "organization",
            "created_at",
        ]
        extra_kwargs = {"api_key_encrypted": {"write_only": True}}

    def get_has_api_key(self, obj):
        return bool(obj.api_key_encrypted)


class AIProviderConfigViewSet(viewsets.ModelViewSet):
    queryset = AIProviderConfiguration.objects.all()
    serializer_class = AIProviderConfigSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "system.configure"


class AIStatusView(APIView):
    """Report current AI provider configuration status without exposing secrets."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        cfg = get_active_ai_config()
        total_tokens = sum(AIUsageRecord.objects.values_list("total_tokens", flat=True))
        return Response(
            {
                "provider": cfg["provider"],
                "model_name": cfg["model_name"],
                "embedding_model": cfg["embedding_model"],
                "is_live_configured": bool(cfg.get("api_key")),
                "mode": "live" if cfg.get("api_key") else "grounded_extractive_local",
                "total_tokens_used": total_tokens,
            }
        )


router = DefaultRouter()
router.register("providers", AIProviderConfigViewSet, basename="ai-providers")

urlpatterns = [
    path("status/", AIStatusView.as_view(), name="ai-status"),
    path("", include(router.urls)),
]
