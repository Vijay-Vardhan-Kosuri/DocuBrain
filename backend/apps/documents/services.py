"""Authorization and upload services for documents."""
from django.db.models import Q

from apps.documents.models import Document


def get_authorized_documents_queryset(user):
    """Return documents the user is allowed to view via workspace membership or explicit share."""
    qs = Document.objects.select_related("organization", "workspace", "uploaded_by", "metadata")
    if user.is_super_admin:
        return qs
    return qs.filter(
        Q(workspace__memberships__user=user)
        | Q(shares__shared_with_user=user, shares__is_revoked=False)
    ).distinct()


def user_can_access_document(user, document: Document, require_edit: bool = False) -> bool:
    """Verify tenant-isolated access to a single document."""
    if user.is_super_admin:
        return True
    is_member = document.workspace.memberships.filter(user=user).exists()
    if is_member:
        return True
    share_qs = document.shares.filter(shared_with_user=user, is_revoked=False)
    if require_edit:
        share_qs = share_qs.filter(permission="edit")
    return share_qs.exists()
