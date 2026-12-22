"""Analytics API calculating live metrics from PostgreSQL/MySQL/SQLite records."""
from django.db.models import Avg, Count, Sum
from django.urls import path
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.ai_engine.models import AIUsageRecord
from apps.conversations.models import Conversation, ConversationMessage
from apps.document_processing.models import DocumentProcessingJob
from apps.documents.serializers import DocumentSerializer
from apps.documents.services import get_authorized_documents_queryset
from apps.extraction.models import ExtractionJob
from apps.organizations.models import Organization
from apps.summarization.models import Summary
from permissions.base import HasRBACPermission


class DashboardAnalyticsView(APIView):
    """User and workspace-level analytics calculated from authorized DB records."""

    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "analytics.view"

    def get(self, request):
        docs = get_authorized_documents_queryset(request.user).filter(is_deleted=False)
        total_docs = docs.count()
        processed_docs = docs.filter(status="completed").count()
        pending_docs = docs.filter(status__in=["uploaded", "queued", "processing", "ocr_required", "indexing"]).count()
        failed_docs = docs.filter(status="failed").count()
        storage_bytes = docs.aggregate(total=Sum("file_size"))["total"] or 0

        success_rate = round((processed_docs / total_docs) * 100, 1) if total_docs else 100.0

        recent_uploads = DocumentSerializer(docs.order_by("-created_at")[:5], many=True).data
        convs = Conversation.objects.filter(user=request.user, is_deleted=False)
        recent_convs = [
            {"id": str(c.id), "title": c.title, "updated_at": c.updated_at}
            for c in convs.order_by("-updated_at")[:5]
        ]

        questions_asked = ConversationMessage.objects.filter(
            conversation__user=request.user, role="user"
        ).count()
        summaries_generated = Summary.objects.filter(document__in=docs).count()
        extractions_run = ExtractionJob.objects.filter(document__in=docs).count()

        by_type = list(docs.values("file_type").annotate(count=Count("id")).order_by("-count"))
        by_status = list(docs.values("status").annotate(count=Count("id")))

        return Response(
            {
                "total_documents": total_docs,
                "processed_documents": processed_docs,
                "pending_documents": pending_docs,
                "failed_documents": failed_docs,
                "storage_bytes": storage_bytes,
                "processing_success_rate": success_rate,
                "questions_asked": questions_asked,
                "summaries_generated": summaries_generated,
                "extractions_run": extractions_run,
                "documents_by_type": by_type,
                "documents_by_status": by_status,
                "recent_uploads": recent_uploads,
                "recent_conversations": recent_convs,
            }
        )


class AdminAnalyticsView(APIView):
    """Organization and platform-wide analytics protected by `analytics.org`."""

    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "analytics.org"

    def get(self, request):
        user = request.user
        if user.is_super_admin:
            orgs = Organization.objects.all()
            users_count = User.objects.count()
            jobs = DocumentProcessingJob.objects.all()
            ai_usage = AIUsageRecord.objects.all()
        else:
            org_ids = user.organization_memberships.values_list("organization_id", flat=True)
            orgs = Organization.objects.filter(id__in=org_ids)
            users_count = User.objects.filter(organization_memberships__organization_id__in=org_ids).distinct().count()
            jobs = DocumentProcessingJob.objects.filter(document__organization_id__in=org_ids)
            ai_usage = AIUsageRecord.objects.filter(organization_id__in=org_ids)

        total_tokens = ai_usage.aggregate(t=Sum("total_tokens"))["t"] or 0
        avg_latency = round(ai_usage.aggregate(l=Avg("latency_ms"))["l"] or 0, 1)
        failed_jobs = jobs.filter(status__in=["failed", "dead_letter"]).count()

        return Response(
            {
                "organization_count": orgs.count(),
                "active_users": users_count,
                "total_processing_jobs": jobs.count(),
                "failed_processing_jobs": failed_jobs,
                "total_ai_tokens": total_tokens,
                "avg_ai_latency_ms": avg_latency,
            }
        )


urlpatterns = [
    path("dashboard/", DashboardAnalyticsView.as_view(), name="analytics-dashboard"),
    path("admin/", AdminAnalyticsView.as_view(), name="analytics-admin"),
]
