"""Views, serializers, and URLs for document summarization."""
from django.http import HttpResponse
from django.urls import include, path
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit.services import log_audit_event
from apps.documents.services import get_authorized_documents_queryset
from apps.summarization.models import Summary
from apps.summarization.services import generate_document_summary
from permissions.base import HasRBACPermission


class SummarySerializer(serializers.ModelSerializer):
    document_title = serializers.CharField(source="document.title", read_only=True)

    class Meta:
        model = Summary
        fields = [
            "id",
            "document",
            "document_title",
            "created_by",
            "mode",
            "target_word_count",
            "content",
            "sections",
            "source_references",
            "provider",
            "model_name",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_by",
            "content",
            "sections",
            "source_references",
            "provider",
            "model_name",
            "created_at",
        ]


class SummaryViewSet(viewsets.ModelViewSet):
    serializer_class = SummarySerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "create": "ai.summarize",
        "regenerate": "ai.summarize",
        "export": "exports.manage",
        "destroy": "ai.summarize",
    }
    filterset_fields = ["document", "mode"]

    def get_queryset(self):
        auth_docs = get_authorized_documents_queryset(self.request.user)
        return Summary.objects.filter(document__in=auth_docs).select_related("document")

    def create(self, request, *args, **kwargs):
        doc_id = request.data.get("document")
        mode = request.data.get("mode", "executive")
        target_wc = request.data.get("target_word_count")
        doc = get_authorized_documents_queryset(request.user).filter(id=doc_id, is_deleted=False).first()
        if not doc:
            return Response({"detail": "Authorized document not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            summary = generate_document_summary(
                document=doc,
                user=request.user,
                mode=mode,
                target_word_count=int(target_wc) if target_wc else None,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        log_audit_event(
            user=request.user,
            organization=doc.organization,
            action="ai.summary_generated",
            resource_type="Summary",
            resource_id=str(summary.id),
            metadata={"document_id": str(doc.id), "mode": mode},
        )
        return Response(SummarySerializer(summary).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def regenerate(self, request, pk=None):
        existing = self.get_object()
        new_summary = generate_document_summary(
            document=existing.document,
            user=request.user,
            mode=request.data.get("mode", existing.mode),
            target_word_count=existing.target_word_count,
        )
        return Response(SummarySerializer(new_summary).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def export(self, request, pk=None):
        summary = self.get_object()
        body = f"# Summary ({summary.mode}) - {summary.document.title}\n\n{summary.content}\n"
        resp = HttpResponse(body, content_type="text/markdown")
        resp["Content-Disposition"] = f'attachment; filename="summary-{summary.id}.md"'
        return resp


router = DefaultRouter()
router.register("", SummaryViewSet, basename="summaries")
urlpatterns = [path("", include(router.urls))]
