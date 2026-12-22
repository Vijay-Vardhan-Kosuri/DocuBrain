"""Serializers, views, and URLs for document processing jobs and logs."""
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.document_processing.models import DocumentProcessingJob, DocumentProcessingLog
from apps.document_processing.tasks import run_processing_pipeline
from permissions.base import HasRBACPermission


class DocumentProcessingLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentProcessingLog
        fields = ["id", "stage", "level", "message", "created_at"]


class DocumentProcessingJobSerializer(serializers.ModelSerializer):
    document_title = serializers.CharField(source="document.title", read_only=True)
    logs = DocumentProcessingLogSerializer(many=True, read_only=True)

    class Meta:
        model = DocumentProcessingJob
        fields = [
            "id",
            "document",
            "document_title",
            "celery_task_id",
            "status",
            "current_stage",
            "progress_percent",
            "retry_count",
            "max_retries",
            "error_message",
            "started_at",
            "completed_at",
            "created_at",
            "logs",
        ]


class ProcessingJobViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DocumentProcessingJobSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "retry": "documents.reprocess",
    }
    filterset_fields = ["status", "document"]

    def get_queryset(self):
        user = self.request.user
        qs = DocumentProcessingJob.objects.select_related("document").prefetch_related("logs")
        if user.is_super_admin:
            return qs
        return qs.filter(document__workspace__memberships__user=user).distinct()

    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        job = self.get_object()
        if job.status not in ("failed", "dead_letter"):
            return Response(
                {"detail": "Only failed or dead-letter jobs can be retried."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        job.retry_count += 1
        job.error_message = ""
        job.save(update_fields=["retry_count", "error_message"])
        updated = run_processing_pipeline(str(job.document_id), str(job.id))
        return Response(DocumentProcessingJobSerializer(updated).data)
