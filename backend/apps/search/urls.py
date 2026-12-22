"""Search API views for full-text, semantic, metadata, recent, and frequent documents."""
import re

from django.db.models import Q
from django.urls import path
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.documents.models import DocumentPage
from apps.documents.serializers import DocumentSerializer
from apps.documents.services import get_authorized_documents_queryset
from apps.rag.services import retrieve_relevant_chunks
from apps.search.models import SearchHistory
from permissions.base import HasRBACPermission


class SearchHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchHistory
        fields = ["id", "query", "search_mode", "result_count", "filters", "created_at"]


def _highlight_snippet(text: str, query: str, window: int = 220) -> str:
    terms = [re.escape(t) for t in query.split() if len(t) > 1]
    if not terms:
        return text[:window]
    pat = re.compile(r"(" + "|".join(terms) + r")", re.IGNORECASE)
    m = pat.search(text)
    if not m:
        return text[:window]
    start = max(0, m.start() - 80)
    end = min(len(text), m.end() + 140)
    snippet = text[start:end]
    return pat.sub(r"<mark>\1</mark>", snippet)


class DocumentSearchView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "search.query"

    def get(self, request):
        query = (request.query_params.get("q") or "").strip()
        mode = request.query_params.get("mode", "hybrid")
        workspace_id = request.query_params.get("workspace_id")
        file_type = request.query_params.get("file_type")
        tag = request.query_params.get("tag")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        docs = get_authorized_documents_queryset(request.user).filter(is_deleted=False)
        if workspace_id:
            docs = docs.filter(workspace_id=workspace_id)
        if file_type:
            docs = docs.filter(file_type__iexact=file_type)
        if tag:
            docs = docs.filter(tags__name__iexact=tag)
        if date_from:
            docs = docs.filter(created_at__date__gte=date_from)
        if date_to:
            docs = docs.filter(created_at__date__lte=date_to)

        results = []
        seen_doc_ids = set()

        if query:
            # 1. Semantic / vector retrieval
            if mode in ("semantic", "hybrid"):
                citations = retrieve_relevant_chunks(
                    user=request.user,
                    question=query,
                    document_ids=[str(d.id) for d in docs],
                    workspace_id=workspace_id,
                    top_k=15,
                )
                for c in citations:
                    seen_doc_ids.add(c.document_id)
                    results.append(
                        {
                            "document_id": c.document_id,
                            "document_title": c.document_title,
                            "page_number": c.page_number,
                            "snippet": _highlight_snippet(c.excerpt, query),
                            "score": c.relevance_score,
                            "match_type": "semantic",
                        }
                    )

            # 2. Full-text & metadata keyword matching
            if mode in ("keyword", "hybrid"):
                kw_docs = docs.filter(
                    Q(title__icontains=query)
                    | Q(original_filename__icontains=query)
                    | Q(category__icontains=query)
                    | Q(metadata__author__icontains=query)
                    | Q(pages__text_content__icontains=query)
                ).distinct()[:20]
                for d in kw_docs:
                    if str(d.id) in seen_doc_ids:
                        continue
                    page = DocumentPage.objects.filter(document=d, text_content__icontains=query).first()
                    snippet = (
                        _highlight_snippet(page.text_content, query)
                        if page
                        else f"Matched document metadata: {d.title} ({d.original_filename})"
                    )
                    results.append(
                        {
                            "document_id": str(d.id),
                            "document_title": d.title,
                            "page_number": page.page_number if page else 1,
                            "snippet": snippet,
                            "score": 0.75,
                            "match_type": "keyword",
                        }
                    )

            SearchHistory.objects.create(
                user=request.user,
                query=query,
                search_mode=mode,
                result_count=len(results),
                filters={"workspace_id": workspace_id, "file_type": file_type, "tag": tag},
            )

        return Response({"query": query, "mode": mode, "count": len(results), "results": results})


class SearchDiscoveryView(APIView):
    """Return search history, recent documents, and frequently accessed documents."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        auth_docs = get_authorized_documents_queryset(request.user).filter(is_deleted=False)
        recent = auth_docs.order_by("-created_at")[:6]
        frequent = auth_docs.order_by("-access_count", "-last_accessed_at")[:6]
        history = SearchHistory.objects.filter(user=request.user)[:10]
        return Response(
            {
                "recent_documents": DocumentSerializer(recent, many=True).data,
                "frequent_documents": DocumentSerializer(frequent, many=True).data,
                "search_history": SearchHistorySerializer(history, many=True).data,
            }
        )


urlpatterns = [
    path("", DocumentSearchView.as_view(), name="search-query"),
    path("discovery/", SearchDiscoveryView.as_view(), name="search-discovery"),
]
