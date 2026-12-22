"""Views, serializers, and URLs for structured extraction and CSV/XLSX/JSON exports."""
import csv
import io
import json

import openpyxl
from django.http import HttpResponse
from django.urls import include, path
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from apps.audit.services import log_audit_event
from apps.documents.services import get_authorized_documents_queryset
from apps.extraction.models import ExtractedField, ExtractedTable, ExtractionJob
from apps.extraction.services import run_extraction_job
from permissions.base import HasRBACPermission


class ExtractedTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExtractedTable
        fields = ["id", "page_number", "table_index", "headers", "rows", "row_count", "column_count"]


class ExtractedFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExtractedField
        fields = [
            "id",
            "field_type",
            "field_name",
            "value",
            "page_number",
            "source_excerpt",
            "confidence",
            "is_validated",
        ]


class ExtractionJobSerializer(serializers.ModelSerializer):
    document_title = serializers.CharField(source="document.title", read_only=True)
    tables = ExtractedTableSerializer(many=True, read_only=True)
    fields = ExtractedFieldSerializer(many=True, read_only=True)

    class Meta:
        model = ExtractionJob
        fields = [
            "id",
            "document",
            "document_title",
            "status",
            "custom_fields_requested",
            "error_message",
            "table_count",
            "field_count",
            "tables",
            "fields",
            "created_at",
        ]


class ExtractionJobViewSet(viewsets.ModelViewSet):
    serializer_class = ExtractionJobSerializer
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "documents.view",
        "retrieve": "documents.view",
        "create": "ai.extract",
        "export": "exports.manage",
        "validate_field": "ai.extract",
    }
    filterset_fields = ["document", "status"]

    def get_queryset(self):
        auth_docs = get_authorized_documents_queryset(self.request.user)
        return ExtractionJob.objects.filter(document__in=auth_docs).prefetch_related("tables", "fields")

    def create(self, request, *args, **kwargs):
        doc_id = request.data.get("document")
        custom_fields = request.data.get("custom_fields", [])
        doc = get_authorized_documents_queryset(request.user).filter(id=doc_id, is_deleted=False).first()
        if not doc:
            return Response({"detail": "Authorized document not found."}, status=status.HTTP_404_NOT_FOUND)
        job = run_extraction_job(doc, request.user, custom_fields=custom_fields)
        log_audit_event(
            user=request.user,
            organization=doc.organization,
            action="ai.extraction_run",
            resource_type="ExtractionJob",
            resource_id=str(job.id),
        )
        return Response(ExtractionJobSerializer(job).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def validate_field(self, request, pk=None):
        job = self.get_object()
        field_id = request.data.get("field_id")
        field_obj = job.fields.filter(id=field_id).first()
        if not field_obj:
            return Response({"detail": "Field not found."}, status=status.HTTP_404_NOT_FOUND)
        field_obj.is_validated = bool(request.data.get("is_validated", True))
        field_obj.save(update_fields=["is_validated"])
        return Response(ExtractedFieldSerializer(field_obj).data)

    @action(detail=True, methods=["get"])
    def export(self, request, pk=None):
        job = self.get_object()
        fmt = request.query_params.get("export_format", "json").lower()

        if fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["Type", "Name", "Value", "Page", "Confidence"])
            for f in job.fields.all():
                writer.writerow([f.field_type, f.field_name, f.value, f.page_number, f.confidence])
            for t in job.tables.all():
                writer.writerow([])
                writer.writerow([f"Table (Page {t.page_number})"])
                if t.headers:
                    writer.writerow(t.headers)
                for row in t.rows:
                    writer.writerow(row)
            resp = HttpResponse(buf.getvalue(), content_type="text/csv")
            resp["Content-Disposition"] = f'attachment; filename="extraction-{job.id}.csv"'
            return resp

        if fmt == "xlsx":
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Extracted Fields"
            ws.append(["Type", "Name", "Value", "Page", "Confidence"])
            for f in job.fields.all():
                ws.append([f.field_type, f.field_name, f.value, f.page_number, f.confidence])
            for idx, t in enumerate(job.tables.all(), start=1):
                tws = wb.create_sheet(title=f"Table_{idx}_P{t.page_number}")
                if t.headers:
                    tws.append(t.headers)
                for row in t.rows:
                    tws.append(row)
            out = io.BytesIO()
            wb.save(out)
            resp = HttpResponse(
                out.getvalue(),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            resp["Content-Disposition"] = f'attachment; filename="extraction-{job.id}.xlsx"'
            return resp

        payload = ExtractionJobSerializer(job).data
        resp = HttpResponse(json.dumps(payload, indent=2, default=str), content_type="application/json")
        resp["Content-Disposition"] = f'attachment; filename="extraction-{job.id}.json"'
        return resp


router = DefaultRouter()
router.register("", ExtractionJobViewSet, basename="extraction")
urlpatterns = [path("", include(router.urls))]
