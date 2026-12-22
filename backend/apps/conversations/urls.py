"""Serializers, views, and URLs for AI Chat Conversations."""
from django.http import HttpResponse
from django.urls import include, path
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit.services import log_audit_event
from apps.conversations.models import Conversation, ConversationMessage, MessageSourceReference
from apps.documents.services import get_authorized_documents_queryset
from apps.rag.services import answer_question_with_rag
from permissions.base import HasRBACPermission


class MessageSourceReferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageSourceReference
        fields = [
            "id",
            "source_ref",
            "document",
            "chunk",
            "document_title",
            "page_number",
            "section_heading",
            "excerpt",
            "relevance_score",
        ]


class ConversationMessageSerializer(serializers.ModelSerializer):
    citations = MessageSourceReferenceSerializer(many=True, read_only=True)

    class Meta:
        model = ConversationMessage
        fields = [
            "id",
            "role",
            "content",
            "confidence",
            "has_sufficient_evidence",
            "model_name",
            "citations",
            "created_at",
        ]


class ConversationSerializer(serializers.ModelSerializer):
    messages = ConversationMessageSerializer(many=True, read_only=True)
    document_ids = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False
    )
    attached_documents = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "user",
            "workspace",
            "title",
            "document_ids",
            "attached_documents",
            "messages",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def get_attached_documents(self, obj):
        return [{"id": str(d.id), "title": d.title, "file_type": d.file_type} for d in obj.documents.all()]


class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "ai.qa",
        "retrieve": "ai.qa",
        "create": "ai.qa",
        "update": "ai.qa",
        "partial_update": "ai.qa",
        "destroy": "ai.qa",
        "ask": "ai.qa",
        "regenerate": "ai.qa",
        "export": "exports.manage",
    }
    search_fields = ["title", "messages__content"]

    def get_queryset(self):
        return (
            Conversation.objects.filter(user=self.request.user, is_deleted=False)
            .prefetch_related("documents", "messages__citations")
            .distinct()
        )

    def perform_create(self, serializer):
        doc_ids = serializer.validated_data.pop("document_ids", [])
        conv = serializer.save(user=self.request.user)
        if doc_ids:
            allowed_docs = get_authorized_documents_queryset(self.request.user).filter(id__in=doc_ids)
            conv.documents.set(allowed_docs)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.save(update_fields=["is_deleted", "updated_at"])

    def _run_turn(self, conv: Conversation, user, question: str, document_ids=None):
        user_msg = ConversationMessage.objects.create(
            conversation=conv, role="user", content=question
        )
        history = [
            {"role": m.role, "content": m.content}
            for m in conv.messages.exclude(id=user_msg.id).order_by("created_at")
        ]
        effective_doc_ids = document_ids or [str(d.id) for d in conv.documents.all()]
        rag_res = answer_question_with_rag(
            user=user,
            question=question,
            document_ids=effective_doc_ids or None,
            workspace_id=str(conv.workspace_id) if conv.workspace_id else None,
            history=history,
        )
        assistant_msg = ConversationMessage.objects.create(
            conversation=conv,
            role="assistant",
            content=rag_res["answer"],
            confidence=rag_res["confidence"],
            has_sufficient_evidence=rag_res["has_sufficient_evidence"],
            model_name=rag_res["model_name"],
        )
        for cit in rag_res["citations"]:
            MessageSourceReference.objects.create(
                message=assistant_msg,
                source_ref=cit["source_ref"],
                document_id=cit["document_id"],
                chunk_id=cit["chunk_id"],
                document_title=cit["document_title"],
                page_number=cit["page_number"],
                section_heading=cit["section_heading"],
                excerpt=cit["excerpt"],
                relevance_score=cit["relevance_score"],
            )
        if conv.title == "New Conversation":
            conv.title = question[:80]
            conv.save(update_fields=["title", "updated_at"])
        else:
            conv.save(update_fields=["updated_at"])

        log_audit_event(
            user=user,
            action="ai.conversation_turn",
            resource_type="Conversation",
            resource_id=str(conv.id),
        )
        return user_msg, assistant_msg

    @action(detail=True, methods=["post"])
    def ask(self, request, pk=None):
        conv = self.get_object()
        question = (request.data.get("question") or "").strip()
        if not question:
            return Response({"detail": "Question is required."}, status=status.HTTP_400_BAD_REQUEST)
        doc_ids = request.data.get("document_ids")
        if doc_ids is not None:
            allowed_docs = get_authorized_documents_queryset(request.user).filter(id__in=doc_ids)
            conv.documents.set(allowed_docs)
        user_msg, assistant_msg = self._run_turn(conv, request.user, question, doc_ids)
        return Response(
            {
                "user_message": ConversationMessageSerializer(user_msg).data,
                "assistant_message": ConversationMessageSerializer(assistant_msg).data,
            }
        )

    @action(detail=True, methods=["post"])
    def regenerate(self, request, pk=None):
        conv = self.get_object()
        last_user = conv.messages.filter(role="user").order_by("-created_at").first()
        if not last_user:
            return Response({"detail": "No user message to regenerate from."}, status=status.HTTP_400_BAD_REQUEST)
        last_assistant = conv.messages.filter(role="assistant", created_at__gte=last_user.created_at).last()
        if last_assistant:
            last_assistant.delete()
        rag_res = answer_question_with_rag(
            user=request.user,
            question=last_user.content,
            document_ids=[str(d.id) for d in conv.documents.all()] or None,
            workspace_id=str(conv.workspace_id) if conv.workspace_id else None,
        )
        assistant_msg = ConversationMessage.objects.create(
            conversation=conv,
            role="assistant",
            content=rag_res["answer"],
            confidence=rag_res["confidence"],
            has_sufficient_evidence=rag_res["has_sufficient_evidence"],
            model_name=rag_res["model_name"],
        )
        for cit in rag_res["citations"]:
            MessageSourceReference.objects.create(
                message=assistant_msg,
                source_ref=cit["source_ref"],
                document_id=cit["document_id"],
                chunk_id=cit["chunk_id"],
                document_title=cit["document_title"],
                page_number=cit["page_number"],
                section_heading=cit["section_heading"],
                excerpt=cit["excerpt"],
                relevance_score=cit["relevance_score"],
            )
        return Response(ConversationMessageSerializer(assistant_msg).data)

    @action(detail=True, methods=["get"])
    def export(self, request, pk=None):
        conv = self.get_object()
        lines = [f"# {conv.title}\n"]
        for m in conv.messages.all():
            lines.append(f"## {m.role.upper()}\n{m.content}\n")
        resp = HttpResponse("\n".join(lines), content_type="text/markdown")
        resp["Content-Disposition"] = f'attachment; filename="conversation-{conv.id}.md"'
        return resp


router = DefaultRouter()
router.register("", ConversationViewSet, basename="conversations")
urlpatterns = [path("", include(router.urls))]
