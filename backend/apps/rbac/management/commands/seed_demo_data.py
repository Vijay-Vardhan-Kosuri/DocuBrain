"""Management command to seed demo users, organization, workspaces, and sample documents."""
import io
import os
import secrets

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import User, UserProfile
from apps.conversations.models import Conversation, ConversationMessage, MessageSourceReference
from apps.document_processing.tasks import run_processing_pipeline
from apps.documents.models import Document, DocumentTag, DocumentVersion
from apps.extraction.services import run_extraction_job
from apps.notifications.services import create_notification
from apps.organizations.models import Organization, OrganizationMembership
from apps.rag.services import answer_question_with_rag
from apps.rbac.models import Role, UserRole
from apps.rbac.services import ensure_default_roles_seeded
from apps.storage.services import generate_storage_key, get_storage_backend
from apps.summarization.services import generate_document_summary
from apps.workspaces.models import Workspace, WorkspaceMembership
from common.utils import compute_sha256

DEMO_USERS = [
    ("superadmin@docubrain.local", "Alex Mercer (Super Admin)", "super_admin", True),
    ("admin@docubrain.local", "Priya Nair (Org Admin)", "organization_admin", False),
    ("manager@docubrain.local", "Marcus Vance (Workspace Manager)", "workspace_manager", False),
    ("analyst@docubrain.local", "Elena Rostova (AI Analyst)", "ai_analyst", False),
    ("user@docubrain.local", "Jordan Lee (Standard User)", "standard_user", False),
    ("viewer@docubrain.local", "Samira Patel (Viewer)", "viewer", False),
    ("auditor@docubrain.local", "David Kim (Auditor)", "auditor", False),
]

SAMPLE_DOCS = [
    {
        "title": "Master Services Agreement 2026",
        "filename": "master_services_agreement_2026.txt",
        "file_type": "txt",
        "mime_type": "text/plain",
        "category": "Contracts",
        "workspace_index": 0,
        "content": (
            "MASTER SERVICES AGREEMENT\n"
            "Effective Date: 2026-01-15\n"
            "Client: Acme Technologies Inc.\n"
            "Provider: DocuBrain Enterprise Solutions LLC\n\n"
            "1. Service Level Agreement (SLA)\n"
            "Provider guarantees 99.95% monthly platform uptime and a 4-hour critical incident response time.\n\n"
            "2. Commercial Terms\n"
            "Annual subscription fee is $75,000 USD, payable within 30 days of invoice.\n"
            "Early renewal discount of 10% applies if renewed 60 days prior to expiration.\n\n"
            "3. Action Items & Compliance\n"
            "Action item: Complete annual SOC 2 Type II and ISO 27001 security review by 2026-09-30.\n"
            "Contact legal@docubrain.local for contract amendments.\n"
        ),
    },
    {
        "title": "Q4 Financial & Cloud Usage Metrics",
        "filename": "q4_financial_metrics.csv",
        "file_type": "csv",
        "mime_type": "text/csv",
        "category": "Finance",
        "workspace_index": 1,
        "content": (
            "Department,Q3_Spend,Q4_Spend,Budget_Variance,Status\n"
            "AI Infrastructure,$42000,$48500,15.4%,On Track\n"
            "Document Storage,$12500,$13200,5.6%,On Track\n"
            "Security & Compliance,$18000,$21000,16.7%,Review\n"
            "Total,$72500,$82700,14.1%,Approved\n"
        ),
    },
    {
        "title": "Information Security & Data Retention Policy",
        "filename": "infosec_retention_policy.txt",
        "file_type": "txt",
        "mime_type": "text/plain",
        "category": "Policies",
        "workspace_index": 0,
        "content": (
            "INFORMATION SECURITY & DATA RETENTION POLICY\n"
            "Last Updated: 2026-02-01\n\n"
            "1. Encryption Standards\n"
            "All uploaded documents are encrypted at rest using AES-256 and in transit via TLS 1.3.\n\n"
            "2. Access Control\n"
            "Access is governed by Role-Based Access Control (RBAC) with strict organization-level isolation.\n"
            "Multi-Factor Authentication (MFA) is recommended for all Organization Admins and Auditors.\n\n"
            "3. Retention\n"
            "Soft-deleted documents are retained for 365 days before permanent purge.\n"
        ),
    },
]


class Command(BaseCommand):
    help = "Seed demo accounts, organization, workspaces, and sample processed documents."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default=os.getenv("DOCUBRAIN_DEMO_PASSWORD", ""),
            help="Password for seeded demo accounts (defaults to DOCUBRAIN_DEMO_PASSWORD or a generated value).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        demo_password = options.get("password") or secrets.token_urlsafe(12)
        ensure_default_roles_seeded()

        users_by_role: dict[str, User] = {}
        for email, full_name, role_slug, is_super in DEMO_USERS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "full_name": full_name,
                    "is_email_verified": True,
                    "is_active": True,
                    "is_super_admin": is_super,
                    "is_superuser": is_super,
                    "is_staff": is_super,
                },
            )
            if created:
                user.set_password(demo_password)
                user.save()
            UserProfile.objects.get_or_create(
                user=user,
                defaults={"job_title": role_slug.replace("_", " ").title(), "department": "DocuBrain Demo"},
            )
            users_by_role[role_slug] = user

        org_admin = users_by_role["organization_admin"]
        org, _ = Organization.objects.get_or_create(
            slug="docubrain-demo-corp",
            defaults={
                "name": "DocuBrain Demo Corp",
                "description": "Pre-seeded demonstration organization.",
                "industry": "Enterprise AI",
                "owner": org_admin,
            },
        )

        ws_legal, _ = Workspace.objects.get_or_create(
            organization=org,
            name="Legal & Compliance",
            defaults={"description": "Contracts, SLAs, and security policies", "created_by": org_admin},
        )
        ws_finance, _ = Workspace.objects.get_or_create(
            organization=org,
            name="Finance & Operations",
            defaults={"description": "Budgets, invoices, and quarterly reports", "created_by": org_admin},
        )
        workspaces = [ws_legal, ws_finance]

        for role_slug, user in users_by_role.items():
            OrganizationMembership.objects.get_or_create(
                organization=org,
                user=user,
                defaults={"is_admin": role_slug in ("super_admin", "organization_admin")},
            )
            for ws in workspaces:
                WorkspaceMembership.objects.get_or_create(
                    workspace=ws,
                    user=user,
                    defaults={"role_label": "manager" if "admin" in role_slug or "manager" in role_slug else "member"},
                )
            role = Role.objects.get(slug=role_slug)
            UserRole.objects.get_or_create(user=user, role=role, organization=org)

        # Seed sample documents idempotently
        storage = get_storage_backend()
        tag_confidential, _ = DocumentTag.objects.get_or_create(
            organization=org, name="Demo", defaults={"color": "#2563eb"}
        )

        seeded_docs: list[Document] = []
        for spec in SAMPLE_DOCS:
            ws = workspaces[spec["workspace_index"]]
            existing = Document.objects.filter(workspace=ws, original_filename=spec["filename"]).first()
            if existing:
                seeded_docs.append(existing)
                continue

            raw_bytes = spec["content"].encode("utf-8")
            checksum = compute_sha256(io.BytesIO(raw_bytes))
            key = generate_storage_key(str(org.id), str(ws.id), spec["filename"])
            storage.save(key, raw_bytes)

            doc = Document.objects.create(
                organization=org,
                workspace=ws,
                uploaded_by=org_admin,
                title=spec["title"],
                original_filename=spec["filename"],
                stored_filename=key,
                file_type=spec["file_type"],
                mime_type=spec["mime_type"],
                file_size=len(raw_bytes),
                checksum_sha256=checksum,
                status="queued",
                category=spec["category"],
            )
            doc.tags.add(tag_confidential)
            DocumentVersion.objects.create(
                document=doc,
                version_number=1,
                stored_filename=key,
                file_size=len(raw_bytes),
                checksum_sha256=checksum,
                uploaded_by=org_admin,
                change_note="Demo seed upload",
            )
            run_processing_pipeline(str(doc.id))
            doc.refresh_from_db()
            seeded_docs.append(doc)

        # Seed sample summary, extraction, and conversation if not present
        if seeded_docs:
            first_doc = seeded_docs[0]
            if not first_doc.summaries.exists():
                generate_document_summary(first_doc, org_admin, mode="executive")
            if not first_doc.extraction_jobs.exists():
                run_extraction_job(first_doc, org_admin)
            if not Conversation.objects.filter(user=org_admin).exists():
                conv = Conversation.objects.create(
                    user=org_admin,
                    workspace=ws_legal,
                    title="MSA Uptime & Pricing Review",
                )
                conv.documents.set([first_doc])
                q = "What is the guaranteed uptime and annual fee?"
                ConversationMessage.objects.create(conversation=conv, role="user", content=q)
                rag = answer_question_with_rag(org_admin, q, document_ids=[str(first_doc.id)])
                ans_msg = ConversationMessage.objects.create(
                    conversation=conv,
                    role="assistant",
                    content=rag["answer"],
                    confidence=rag["confidence"],
                    has_sufficient_evidence=rag["has_sufficient_evidence"],
                    model_name=rag["model_name"],
                )
                for cit in rag["citations"]:
                    MessageSourceReference.objects.create(
                        message=ans_msg,
                        source_ref=cit["source_ref"],
                        document_id=cit["document_id"],
                        chunk_id=cit["chunk_id"],
                        document_title=cit["document_title"],
                        page_number=cit["page_number"],
                        section_heading=cit["section_heading"],
                        excerpt=cit["excerpt"],
                        relevance_score=cit["relevance_score"],
                    )
            create_notification(
                user=org_admin,
                title="Welcome to DocuBrain",
                message="Demo workspace, sample documents, and AI insights are ready.",
                category="workspace",
                link="/documents",
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(users_by_role)} demo users and {len(seeded_docs)} documents."
            )
        )
