"""URL routing for system administration."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.administration.views import SystemConfigurationViewSet

router = DefaultRouter()
router.register("config", SystemConfigurationViewSet, basename="system-config")

urlpatterns = [path("", include(router.urls))]
