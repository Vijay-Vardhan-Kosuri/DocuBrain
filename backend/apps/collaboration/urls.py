"""Views, serializers, and URLs for document sharing, comments, and annotations."""
from django.urls import include, path
from django.utils import timezone
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.accounts.models import User
from apps.audit.services import log_audit_event
from apps.collaboration.models import DocumentAnnotation, DocumentComment, DocumentShare
from apps.documents.services import get_authorized_documents_queryset, user_can_access_document
from apps.notifications.services import create_notification
from permissions.base import HasRBACPermission


class DocumentShareSerializer(serializers.ModelSerializer):
    document_title = serializers.CharField(source="document.title", read_only=True)
    shared_with_email = serializers.CharField(source="shared_with_user.email", read_only=True)
    shared_by_email = serializers.CharField(source="shared_by.email", read_only=True)

    class Meta:
        model = DocumentShare
        fields = [
            "id",
            "document",
            "document_title",
            "shared_by",
            "shared_by_email",
            "shared_with_user",
            "shared_with_email",
            "permission",
            "is_revoked",
            "revoked_at",
            "created_at",
        ]
        read_only_fields = ["id", "shared_by", "is_revoked", "revoked_at", "created_at"]


class DocumentCommentSerializer(serializers.ModelSerializer):
    author_email = serializers.CharField(source="author.email", read_only=True)
    author_name = serializers.CharField(source="author.full_name", read_only=True)

    class Meta:
        model = DocumentComment
        fields = [
            "id",
            "document",
            "author",
            "author_email",
            "author_name",
            "content",
            "is_internal_note",
            "page_number",
            "created_at",
        ]
        read_only_fields = ["id", "author", "created_at"]


class DocumentAnnotationSerializer(serializers.ModelSerializer):
    author_email = serializers.CharField(source="author.email", read_only=True)

    class Meta:
        model = DocumentAnnotation
        fields = [
            "id",
            "document",
            "author",
            "author_email",
            "page_number",
            "selected_text",
            "note",
            "highlight_color",
            "created_at",
        ]
        read_only_fields = ["id", "author", "created_at"]


class DocumentShareViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentShareSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "create": "documents.share",
        "revoke": "documents.share",
        "shared_with_me": "documents.view",
    }

    def get_queryset(self):
        auth_docs = get_authorized_documents_queryset(self.request.user)
        return DocumentShare.objects.filter(document__in=auth_docs).select_related(
            "document", "shared_with_user", "shared_by"
        )

    def create(self, request, *args, **kwargs):
        doc_id = request.data.get("document")
        email = (request.data.get("email") or "").strip().lower()
        perm = request.data.get("permission", "view")
        doc = get_authorized_documents_queryset(request.user).filter(id=doc_id, is_deleted=False).first()
        if not doc:
            return Response({"detail": "Authorized document not found."}, status=status.HTTP_404_NOT_FOUND)
        target_user = User.objects.filter(email__iexact=email).first()
        if not target_user:
            return Response({"detail": "Target user not found."}, status=status.HTTP_404_NOT_FOUND)

        share, _ = DocumentShare.objects.update_or_create(
            document=doc,
            shared_with_user=target_user,
            defaults={
                "shared_by": request.user,
                "permission": perm if perm in ("view", "edit") else "view",
                "is_revoked": False,
                "revoked_at": None,
            },
        )
        create_notification(
            user=target_user,
            title="Document Shared With You",
            message=f"{request.user.email} shared '{doc.title}' ({share.permission} access).",
            category="collaboration",
            link=f"/documents/{doc.id}",
        )
        log_audit_event(
            user=request.user,
            organization=doc.organization,
            action="document.shared",
            resource_type="DocumentShare",
            resource_id=str(share.id),
            metadata={"document_id": str(doc.id), "shared_with": target_user.email, "permission": share.permission},
        )
        return Response(DocumentShareSerializer(share).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        share = self.get_object()
        share.is_revoked = True
        share.revoked_at = timezone.now()
        share.save(update_fields=["is_revoked", "revoked_at"])
        log_audit_event(
            user=request.user,
            organization=share.document.organization,
            action="document.share_revoked",
            resource_type="DocumentShare",
            resource_id=str(share.id),
        )
        return Response({"status": "revoked"})

    @action(detail=False, methods=["get"])
    def shared_with_me(self, request):
        shares = DocumentShare.objects.filter(
            shared_with_user=request.user, is_revoked=False, document__is_deleted=False
        ).select_related("document", "shared_by")
        return Response(DocumentShareSerializer(shares, many=True).data)


class DocumentCommentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentCommentSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "create": "collaboration.comment",
        "destroy": "collaboration.comment",
    }
    filterset_fields = ["document"]

    def get_queryset(self):
        auth_docs = get_authorized_documents_queryset(self.request.user)
        return DocumentComment.objects.filter(document__in=auth_docs).select_related("author")

    def perform_create(self, serializer):
        doc = serializer.validated_data["document"]
        if not user_can_access_document(self.request.user, doc):
            raise PermissionError("Access denied to this document.")
        comment = serializer.save(author=self.request.user)
        log_audit_event(
            user=self.request.user,
            organization=doc.organization,
            action="document.commented",
            resource_type="DocumentComment",
            resource_id=str(comment.id),
        )


class DocumentAnnotationViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentAnnotationSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "create": "collaboration.comment",
        "destroy": "collaboration.comment",
    }
    filterset_fields = ["document"]

    def get_queryset(self):
        auth_docs = get_authorized_documents_queryset(self.request.user)
        return DocumentAnnotation.objects.filter(document__in=auth_docs).select_related("author")

    def perform_create(self, serializer):
        doc = serializer.validated_data["document"]
        if not user_can_access_document(self.request.user, doc):
            raise PermissionError("Access denied to this document.")
        serializer.save(author=self.request.user)


router = DefaultRouter()
router.register("shares", DocumentShareViewSet, basename="document-shares")
router.register("comments", DocumentCommentViewSet, basename="document-comments")
router.register("annotations", DocumentAnnotationViewSet, basename="document-annotations")

urlpatterns = [path("", include(router.urls))]
