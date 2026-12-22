"""URL routing for documents and tags."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.documents.views import DocumentTagViewSet, DocumentViewSet

router = DefaultRouter()
router.register("tags", DocumentTagViewSet, basename="document-tags")
router.register("", DocumentViewSet, basename="documents")

urlpatterns = [path("", include(router.urls))]
