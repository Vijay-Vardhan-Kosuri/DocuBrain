"""URL routing for document processing jobs."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.document_processing.views import ProcessingJobViewSet

router = DefaultRouter()
router.register("jobs", ProcessingJobViewSet, basename="processing-jobs")

urlpatterns = [path("", include(router.urls))]
