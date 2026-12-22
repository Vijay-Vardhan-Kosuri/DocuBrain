"""RAG API views and URLs."""
from django.urls import path
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import log_audit_event
from apps.rag.services import answer_question_with_rag, generate_suggested_questions
from permissions.base import HasRBACPermission


class RAGQueryView(APIView):
    """Ask a natural-language question across one, multiple, or workspace documents."""

    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "ai.qa"

    def post(self, request):
        question = (request.data.get("question") or "").strip()
        if not question:
            return Response({"detail": "Question is required."}, status=status.HTTP_400_BAD_REQUEST)
        document_ids = request.data.get("document_ids") or None
        workspace_id = request.data.get("workspace_id")
        result = answer_question_with_rag(
            user=request.user,
            question=question,
            document_ids=document_ids,
            workspace_id=workspace_id,
        )
        log_audit_event(
            user=request.user,
            action="ai.question_asked",
            resource_type="RAGQuery",
            metadata={"question_length": len(question), "citation_count": len(result["citations"])},
        )
        return Response(result)


class SuggestedQuestionsView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "ai.qa"

    def get(self, request):
        doc_id = request.query_params.get("document_id")
        return Response({"questions": generate_suggested_questions(request.user, doc_id)})


urlpatterns = [
    path("query/", RAGQueryView.as_view(), name="rag-query"),
    path("suggestions/", SuggestedQuestionsView.as_view(), name="rag-suggestions"),
]
