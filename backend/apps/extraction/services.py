"""Real table and entity extraction service for supported document formats."""
import re

from apps.document_processing.extractors import extract_document_content
from apps.documents.models import Document
from apps.extraction.models import ExtractedField, ExtractedTable, ExtractionJob
from apps.storage.services import get_storage_backend

ENTITY_PATTERNS = {
    "date": re.compile(
        r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b",
        re.IGNORECASE,
    ),
    "financial_amount": re.compile(r"(?:\$|USD|EUR|GBP|INR)\s?\d[\d,]*(?:\.\d{1,2})?"),
    "percentage": re.compile(r"\b\d+(?:\.\d+)?%"),
    "contact_email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "contact_phone": re.compile(r"(?:\+?\d{1,3}[\s-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}"),
    "organization": re.compile(
        r"\b[A-Z][A-Za-z0-9&\s]{2,40}(?:Inc\.|LLC|Ltd\.|Corp\.|Corporation|Technologies|Solutions|Group)\b"
    ),
}


def run_extraction_job(document: Document, user, custom_fields: list[str] | None = None) -> ExtractionJob:
    """Extract tables, entities, action items, key clauses, and custom fields from a document."""
    custom_fields = custom_fields or []
    job = ExtractionJob.objects.create(
        document=document,
        created_by=user,
        custom_fields_requested=custom_fields,
    )
    try:
        storage = get_storage_backend()
        raw_bytes = storage.read(document.stored_filename)
        extracted = extract_document_content(document.file_type, raw_bytes)

        table_count = 0
        field_count = 0

        for page in extracted.pages:
            # 1. Tables from native parser
            for idx, tbl in enumerate(page.tables):
                if not tbl:
                    continue
                headers = tbl[0] if len(tbl) > 0 else []
                rows = tbl[1:] if len(tbl) > 1 else []
                ExtractedTable.objects.create(
                    job=job,
                    document=document,
                    page_number=page.page_number,
                    table_index=idx,
                    headers=headers,
                    rows=rows,
                    row_count=len(rows),
                    column_count=len(headers),
                )
                table_count += 1

            # 2. Markdown/pipe-delimited tables in plain text
            pipe_lines = [ln for ln in page.text.splitlines() if ln.count("|") >= 2]
            if not page.tables and len(pipe_lines) >= 2:
                parsed = [[c.strip() for c in ln.strip("|").split("|")] for ln in pipe_lines]
                headers = parsed[0]
                rows = [r for r in parsed[1:] if not all(set(c) <= {"-", ":"} for c in r)]
                if rows:
                    ExtractedTable.objects.create(
                        job=job,
                        document=document,
                        page_number=page.page_number,
                        table_index=0,
                        headers=headers,
                        rows=rows,
                        row_count=len(rows),
                        column_count=len(headers),
                    )
                    table_count += 1

            # 3. Structured entities via regex
            for ftype, pattern in ENTITY_PATTERNS.items():
                seen = set()
                for match in pattern.finditer(page.text):
                    val = match.group(0).strip()
                    if val in seen:
                        continue
                    seen.add(val)
                    start = max(0, match.start() - 40)
                    end = min(len(page.text), match.end() + 40)
                    ExtractedField.objects.create(
                        job=job,
                        document=document,
                        field_type=ftype,
                        field_name=ftype.replace("_", " ").title(),
                        value=val,
                        page_number=page.page_number,
                        source_excerpt=page.text[start:end],
                        confidence=0.9,
                    )
                    field_count += 1

            # 4. Action items & key clauses
            for line in page.text.splitlines():
                low = line.lower().strip()
                if any(k in low for k in ("action item", "must ", "shall ", "deadline", "deliverable")):
                    ExtractedField.objects.create(
                        job=job,
                        document=document,
                        field_type="action_or_clause",
                        field_name="Key Clause / Action Item",
                        value=line.strip()[:500],
                        page_number=page.page_number,
                        source_excerpt=line.strip()[:500],
                        confidence=0.82,
                    )
                    field_count += 1

            # 5. Custom user-defined fields (e.g. "Invoice Number", "Contract Term")
            for cf in custom_fields:
                cf_clean = cf.strip()
                if not cf_clean:
                    continue
                cf_pat = re.compile(rf"{re.escape(cf_clean)}\s*[:\-]\s*(.+)", re.IGNORECASE)
                for m in cf_pat.finditer(page.text):
                    ExtractedField.objects.create(
                        job=job,
                        document=document,
                        field_type="custom",
                        field_name=cf_clean,
                        value=m.group(1).strip()[:300],
                        page_number=page.page_number,
                        source_excerpt=m.group(0).strip()[:300],
                        confidence=0.88,
                    )
                    field_count += 1

        job.table_count = table_count
        job.field_count = field_count
        job.status = "completed"
        job.save(update_fields=["table_count", "field_count", "status"])
    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.save(update_fields=["status", "error_message"])
    return job
