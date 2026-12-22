"""Root URL configuration for DocuBrain API v1."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from apps.administration.views import HealthCheckView

api_v1_patterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("auth/", include("apps.authentication.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("rbac/", include("apps.rbac.urls")),
    path("organizations/", include("apps.organizations.urls")),
    path("workspaces/", include("apps.workspaces.urls")),
    path("documents/", include("apps.documents.urls")),
    path("processing/", include("apps.document_processing.urls")),
    path("ai/", include("apps.ai_engine.urls")),
    path("rag/", include("apps.rag.urls")),
    path("conversations/", include("apps.conversations.urls")),
    path("summarization/", include("apps.summarization.urls")),
    path("extraction/", include("apps.extraction.urls")),
    path("search/", include("apps.search.urls")),
    path("collaboration/", include("apps.collaboration.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("audit/", include("apps.audit.urls")),
    path("admin-panel/", include("apps.administration.urls")),
    path("billing/", include("apps.billing.urls")),
    path("integrations/", include("apps.integrations.urls")),
]

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/v1/", include(api_v1_patterns)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
