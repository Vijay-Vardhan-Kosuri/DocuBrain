"""URL routing for organizations app."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.organizations.views import OrganizationViewSet

router = DefaultRouter()
router.register("", OrganizationViewSet, basename="organizations")

urlpatterns = [path("", include(router.urls))]
