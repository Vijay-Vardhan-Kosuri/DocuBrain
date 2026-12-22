"""Service for recording immutable audit log entries."""
from apps.audit.models import AuditLog
from common.utils import get_client_ip, get_user_agent
from middleware.audit_context import get_current_request


def log_audit_event(
    user=None,
    organization=None,
    action: str = "",
    resource_type: str = "",
    resource_id: str = "",
    metadata: dict | None = None,
) -> AuditLog:
    req = get_current_request()
    return AuditLog.objects.create(
        actor=user,
        actor_email=getattr(user, "email", "system") if user else "system",
        organization=organization,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id or ""),
        ip_address=get_client_ip(req),
        user_agent=get_user_agent(req),
        metadata=metadata or {},
    )
