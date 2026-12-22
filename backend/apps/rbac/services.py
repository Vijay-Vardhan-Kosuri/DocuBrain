"""RBAC seeding, permission resolution with inheritance, and tenant-aware checks."""
from django.db import transaction

from apps.rbac.models import Permission, Role, RolePermission, UserRole

DEFAULT_PERMISSIONS = [
    # Authentication & Users
    ("auth.manage", "Manage Authentication Settings", "authentication"),
    ("users.view", "View Users", "users"),
    ("users.manage", "Manage Users", "users"),
    # RBAC
    ("rbac.view", "View Roles and Permissions", "rbac"),
    ("rbac.manage", "Manage Roles and Permissions", "rbac"),
    # Organizations & Workspaces
    ("organizations.view", "View Organizations", "organizations"),
    ("organizations.manage", "Manage Organizations", "organizations"),
    ("workspaces.view", "View Workspaces", "workspaces"),
    ("workspaces.manage", "Manage Workspaces", "workspaces"),
    # Documents
    ("documents.upload", "Upload Documents", "documents"),
    ("documents.view", "View Documents", "documents"),
    ("documents.edit", "Edit Document Metadata", "documents"),
    ("documents.delete", "Delete Documents", "documents"),
    ("documents.share", "Share Documents", "documents"),
    ("documents.reprocess", "Reprocess Documents", "documents"),
    # AI & Intelligence
    ("ai.qa", "AI Question Answering", "ai"),
    ("ai.summarize", "AI Summarization", "ai"),
    ("ai.extract", "Structured Data Extraction", "extraction"),
    ("exports.manage", "Export Data and Reports", "exports"),
    # Search & Collaboration
    ("search.query", "Search Documents", "search"),
    ("collaboration.comment", "Comment and Annotate Documents", "collaboration"),
    # Analytics, Audit, Billing, System
    ("analytics.view", "View Analytics", "analytics"),
    ("analytics.org", "View Organization Analytics", "analytics"),
    ("audit.view", "View Audit Logs", "audit"),
    ("billing.manage", "Manage Billing", "billing"),
    ("system.configure", "Configure System Settings", "system"),
]

ROLE_DEFINITIONS = {
    "super_admin": {
        "name": "Super Admin",
        "hierarchy_level": 100,
        "description": "Highest-privileged global administrator with unrestricted platform access.",
        "permissions": [p[0] for p in DEFAULT_PERMISSIONS],
    },
    "organization_admin": {
        "name": "Organization Admin",
        "hierarchy_level": 90,
        "description": "Manages users, workspaces, roles, and resources within their organization.",
        "permissions": [
            "users.view", "users.manage", "rbac.view", "rbac.manage",
            "organizations.view", "organizations.manage",
            "workspaces.view", "workspaces.manage",
            "documents.upload", "documents.view", "documents.edit", "documents.delete",
            "documents.share", "documents.reprocess",
            "ai.qa", "ai.summarize", "ai.extract", "exports.manage",
            "search.query", "collaboration.comment",
            "analytics.view", "analytics.org", "audit.view", "billing.manage",
        ],
    },
    "workspace_manager": {
        "name": "Workspace Manager",
        "hierarchy_level": 75,
        "description": "Manages assigned workspaces, workspace members, and workspace documents.",
        "permissions": [
            "users.view", "workspaces.view", "workspaces.manage",
            "documents.upload", "documents.view", "documents.edit", "documents.delete",
            "documents.share", "documents.reprocess",
            "ai.qa", "ai.summarize", "ai.extract", "exports.manage",
            "search.query", "collaboration.comment", "analytics.view",
        ],
    },
    "document_manager": {
        "name": "Document Manager",
        "hierarchy_level": 60,
        "description": "Uploads, organizes, versions, shares, and manages authorized documents.",
        "permissions": [
            "workspaces.view",
            "documents.upload", "documents.view", "documents.edit", "documents.delete",
            "documents.share", "documents.reprocess",
            "ai.qa", "ai.summarize", "ai.extract", "exports.manage",
            "search.query", "collaboration.comment", "analytics.view",
        ],
    },
    "ai_analyst": {
        "name": "AI Analyst",
        "hierarchy_level": 50,
        "description": "Performs AI question answering, summarization, extraction, and analytics.",
        "permissions": [
            "workspaces.view", "documents.view",
            "ai.qa", "ai.summarize", "ai.extract", "exports.manage",
            "search.query", "collaboration.comment", "analytics.view",
        ],
    },
    "standard_user": {
        "name": "Standard User",
        "hierarchy_level": 40,
        "description": "Uploads and analyzes documents within authorized workspaces.",
        "permissions": [
            "workspaces.view",
            "documents.upload", "documents.view", "documents.edit", "documents.share",
            "ai.qa", "ai.summarize", "ai.extract", "exports.manage",
            "search.query", "collaboration.comment", "analytics.view",
        ],
    },
    "viewer": {
        "name": "Viewer",
        "hierarchy_level": 20,
        "description": "Read-only access to authorized documents, summaries, and search.",
        "permissions": [
            "workspaces.view", "documents.view", "search.query", "analytics.view",
        ],
    },
    "auditor": {
        "name": "Auditor",
        "hierarchy_level": 30,
        "description": "Accesses audit trails, compliance records, and read-only analytics.",
        "permissions": [
            "workspaces.view", "documents.view", "audit.view", "analytics.view", "analytics.org", "rbac.view",
        ],
    },
}


@transaction.atomic
def ensure_default_roles_seeded() -> None:
    """Idempotently seed all default permissions and the 8 required roles."""
    perm_map: dict[str, Permission] = {}
    for code, name, category in DEFAULT_PERMISSIONS:
        perm, _ = Permission.objects.get_or_create(
            code=code,
            defaults={"name": name, "category": category},
        )
        perm_map[code] = perm

    for slug, spec in ROLE_DEFINITIONS.items():
        role, _ = Role.objects.get_or_create(
            slug=slug,
            defaults={
                "name": spec["name"],
                "description": spec["description"],
                "is_system": True,
                "hierarchy_level": spec["hierarchy_level"],
            },
        )
        for p_code in spec["permissions"]:
            if p_code in perm_map:
                RolePermission.objects.get_or_create(role=role, permission=perm_map[p_code])


def get_role_effective_permissions(role: Role, visited: set | None = None) -> set[str]:
    """Resolve permissions for a role including inherited parent role permissions."""
    if visited is None:
        visited = set()
    if role.id in visited:
        return set()
    visited.add(role.id)

    codes = set(
        RolePermission.objects.filter(role=role).values_list("permission__code", flat=True)
    )
    if role.parent_role:
        codes |= get_role_effective_permissions(role.parent_role, visited)
    return codes


def get_user_roles(user, organization_id=None, workspace_id=None):
    """Return UserRole assignments applicable to the user and optional tenant scope."""
    qs = UserRole.objects.filter(user=user).select_related("role", "role__parent_role")
    if organization_id:
        qs = qs.filter(organization_id__in=[organization_id, None])
    if workspace_id:
        qs = qs.filter(workspace_id__in=[workspace_id, None])
    return qs


def get_user_permission_codes(user, organization_id=None, workspace_id=None) -> set[str]:
    """Return all effective permission codes for a user."""
    if not user or not user.is_authenticated:
        return set()
    if getattr(user, "is_super_admin", False):
        return {p[0] for p in DEFAULT_PERMISSIONS} | set(
            Permission.objects.values_list("code", flat=True)
        )
    codes: set[str] = set()
    for ur in get_user_roles(user, organization_id=organization_id, workspace_id=workspace_id):
        codes |= get_role_effective_permissions(ur.role)
    return codes


def user_has_permission(user, permission_code: str, organization_id=None, workspace_id=None) -> bool:
    """Check whether a user holds a given permission code in the requested scope."""
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "is_super_admin", False):
        return True
    return permission_code in get_user_permission_codes(
        user, organization_id=organization_id, workspace_id=workspace_id
    )
