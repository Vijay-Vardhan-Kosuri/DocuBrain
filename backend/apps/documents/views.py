"""Views for document upload (single/batch), management, preview, download, versioning, and trash."""
import mimetypes

from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.documents.models import Document, DocumentPage, DocumentTag, DocumentVersion
from apps.documents.serializers import (
    DocumentPageSerializer,
    DocumentSerializer,
    DocumentTagSerializer,
    DocumentVersionSerializer,
)
from apps.documents.services import get_authorized_documents_queryset, user_can_access_document
from apps.storage.services import generate_storage_key, get_storage_backend
from apps.workspaces.models import Workspace
from common.utils import compute_sha256
from common.validators import sanitize_filename, validate_upload_file
from permissions.base import HasRBACPermission


class DocumentTagViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentTagSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "create": "documents.edit",
        "update": "documents.edit",
        "partial_update": "documents.edit",
        "destroy": "documents.edit",
    }

    def get_queryset(self):
        user = self.request.user
        if user.is_super_admin:
            return DocumentTag.objects.all()
        org_ids = user.organization_memberships.values_list("organization_id", flat=True)
        return DocumentTag.objects.filter(organization_id__in=org_ids)


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "create": "documents.upload",
        "batch_upload": "documents.upload",
        "update": "documents.edit",
        "partial_update": "documents.edit",
        "destroy": "documents.delete",
        "restore": "documents.delete",
        "download": "documents.view",
        "preview": "documents.view",
        "pages": "documents.view",
        "versions": "documents.view",
        "reprocess": "documents.reprocess",
        "add_tag": "documents.edit",
    }
    search_fields = ["title", "original_filename", "category"]
    filterset_fields = ["workspace", "file_type", "status", "category", "is_deleted"]
    ordering_fields = ["created_at", "title", "file_size", "updated_at"]

    def get_queryset(self):
        qs = get_authorized_documents_queryset(self.request.user)
        include_deleted = self.request.query_params.get("include_deleted", "false").lower() == "true"
        if not include_deleted and self.action not in ("restore",):
            qs = qs.filter(is_deleted=False)
        return qs

    def _save_single_file(self, file_obj, workspace: Workspace, user, title: str = "", category: str = "General"):
        ext, size = validate_upload_file(file_obj)
        safe_name = sanitize_filename(file_obj.name)
        checksum = compute_sha256(file_obj)
        content_bytes = file_obj.read()
        mime_type = getattr(file_obj, "content_type", None) or mimetypes.guess_type(safe_name)[0] or "application/octet-stream"

        existing = Document.objects.filter(
            workspace=workspace, checksum_sha256=checksum, is_deleted=False
        ).first()

        if existing:
            if workspace.duplicate_policy == "reject":
                raise ValueError(f"Duplicate document '{safe_name}' rejected by workspace policy.")
            if workspace.duplicate_policy == "version":
                storage = get_storage_backend()
                key = generate_storage_key(str(workspace.organization_id), str(workspace.id), safe_name)
                storage.save(key, content_bytes)
                existing.current_version += 1
                existing.stored_filename = key
                existing.file_size = size
                existing.status = "queued"
                existing.save(update_fields=["current_version", "stored_filename", "file_size", "status", "updated_at"])
                DocumentVersion.objects.create(
                    document=existing,
                    version_number=existing.current_version,
                    stored_filename=key,
                    file_size=size,
                    checksum_sha256=checksum,
                    uploaded_by=user,
                    change_note="Duplicate upload saved as new version",
                )
                from apps.document_processing.tasks import enqueue_document_processing

                enqueue_document_processing(str(existing.id))
                return existing, False

        storage = get_storage_backend()
        key = generate_storage_key(str(workspace.organization_id), str(workspace.id), safe_name)
        storage.save(key, content_bytes)

        doc = Document.objects.create(
            organization=workspace.organization,
            workspace=workspace,
            uploaded_by=user,
            title=title or safe_name,
            original_filename=safe_name,
            stored_filename=key,
            file_type=ext,
            mime_type=mime_type,
            file_size=size,
            checksum_sha256=checksum,
            status="queued",
            category=category or "General",
        )
        DocumentVersion.objects.create(
            document=doc,
            version_number=1,
            stored_filename=key,
            file_size=size,
            checksum_sha256=checksum,
            uploaded_by=user,
            change_note="Initial upload",
        )
        from apps.document_processing.tasks import enqueue_document_processing

        enqueue_document_processing(str(doc.id))
        return doc, True

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        workspace_id = request.data.get("workspace")
        file_obj = request.FILES.get("file")
        if not workspace_id or not file_obj:
            return Response(
                {"detail": "Both 'workspace' and 'file' are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        workspace = Workspace.objects.filter(id=workspace_id).first()
        if not workspace:
            return Response({"detail": "Workspace not found."}, status=status.HTTP_404_NOT_FOUND)
        if not request.user.is_super_admin and not workspace.memberships.filter(user=request.user).exists():
            return Response({"detail": "You do not have access to this workspace."}, status=status.HTTP_403_FORBIDDEN)

        try:
            doc, created = self._save_single_file(
                file_obj=file_obj,
                workspace=workspace,
                user=request.user,
                title=request.data.get("title", ""),
                category=request.data.get("category", "General"),
            )
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        log_audit_event(
            user=request.user,
            organization=workspace.organization,
            action="document.uploaded",
            resource_type="Document",
            resource_id=str(doc.id),
            metadata={"filename": doc.original_filename, "file_size": doc.file_size},
        )
        return Response(
            DocumentSerializer(doc, context={"request": request}).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @action(detail=False, methods=["post"])
    @transaction.atomic
    def batch_upload(self, request):
        workspace_id = request.data.get("workspace")
        files = request.FILES.getlist("files")
        if not workspace_id or not files:
            return Response(
                {"detail": "Both 'workspace' and 'files' are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        workspace = Workspace.objects.filter(id=workspace_id).first()
        if not workspace:
            return Response({"detail": "Workspace not found."}, status=status.HTTP_404_NOT_FOUND)
        if not request.user.is_super_admin and not workspace.memberships.filter(user=request.user).exists():
            return Response({"detail": "Access denied to workspace."}, status=status.HTTP_403_FORBIDDEN)

        uploaded = []
        errors = []
        for f in files:
            try:
                doc, _ = self._save_single_file(
                    file_obj=f,
                    workspace=workspace,
                    user=request.user,
                    category=request.data.get("category", "General"),
                )
                uploaded.append(DocumentSerializer(doc, context={"request": request}).data)
            except Exception as exc:
                errors.append({"filename": getattr(f, "name", "unknown"), "error": str(exc)})

        return Response({"uploaded": uploaded, "errors": errors}, status=status.HTTP_201_CREATED if uploaded else status.HTTP_400_BAD_REQUEST)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.deleted_at = timezone.now()
        instance.deleted_by = self.request.user
        instance.save(update_fields=["is_deleted", "deleted_at", "deleted_by", "updated_at"])
        log_audit_event(
            user=self.request.user,
            organization=instance.organization,
            action="document.deleted",
            resource_type="Document",
            resource_id=str(instance.id),
        )

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        doc = Document.objects.filter(id=pk, is_deleted=True).first()
        if not doc:
            return Response({"detail": "Deleted document not found."}, status=status.HTTP_404_NOT_FOUND)
        if not user_can_access_document(request.user, doc, require_edit=True):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        doc.is_deleted = False
        doc.deleted_at = None
        doc.deleted_by = None
        doc.save(update_fields=["is_deleted", "deleted_at", "deleted_by", "updated_at"])
        log_audit_event(
            user=request.user,
            organization=doc.organization,
            action="document.restored",
            resource_type="Document",
            resource_id=str(doc.id),
        )
        return Response(DocumentSerializer(doc).data)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        doc = self.get_object()
        storage = get_storage_backend()
        if not storage.exists(doc.stored_filename):
            return Response({"detail": "Stored file not found."}, status=status.HTTP_404_NOT_FOUND)
        data = storage.read(doc.stored_filename)
        doc.access_count += 1
        doc.last_accessed_at = timezone.now()
        doc.save(update_fields=["access_count", "last_accessed_at"])
        log_audit_event(
            user=request.user,
            organization=doc.organization,
            action="document.downloaded",
            resource_type="Document",
            resource_id=str(doc.id),
        )
        resp = HttpResponse(data, content_type=doc.mime_type)
        resp["Content-Disposition"] = f'attachment; filename="{doc.original_filename}"'
        return resp

    @action(detail=True, methods=["get"])
    def preview(self, request, pk=None):
        doc = self.get_object()
        storage = get_storage_backend()
        if not storage.exists(doc.stored_filename):
            return Response({"detail": "Stored file not found."}, status=status.HTTP_404_NOT_FOUND)
        data = storage.read(doc.stored_filename)
        doc.access_count += 1
        doc.last_accessed_at = timezone.now()
        doc.save(update_fields=["access_count", "last_accessed_at"])
        resp = HttpResponse(data, content_type=doc.mime_type)
        resp["Content-Disposition"] = f'inline; filename="{doc.original_filename}"'
        return resp

    @action(detail=True, methods=["get"])
    def pages(self, request, pk=None):
        doc = self.get_object()
        pages = DocumentPage.objects.filter(document=doc)
        return Response(DocumentPageSerializer(pages, many=True).data)

    @action(detail=True, methods=["get"])
    def versions(self, request, pk=None):
        doc = self.get_object()
        versions = doc.versions.all()
        return Response(DocumentVersionSerializer(versions, many=True).data)

    @action(detail=True, methods=["post"])
    def reprocess(self, request, pk=None):
        doc = self.get_object()
        doc.status = "reprocessing"
        doc.save(update_fields=["status", "updated_at"])
        from apps.document_processing.tasks import enqueue_document_processing

        job = enqueue_document_processing(str(doc.id))
        return Response({"status": "reprocessing", "job_id": str(job.id)})

    @action(detail=True, methods=["post"])
    def add_tag(self, request, pk=None):
        doc = self.get_object()
        tag_name = (request.data.get("name") or "").strip()
        if not tag_name:
            return Response({"detail": "Tag name is required."}, status=status.HTTP_400_BAD_REQUEST)
        tag, _ = DocumentTag.objects.get_or_create(
            organization=doc.organization,
            name=tag_name,
            defaults={"color": request.data.get("color", "#2563eb")},
        )
        doc.tags.add(tag)
        return Response(DocumentSerializer(doc).data)
