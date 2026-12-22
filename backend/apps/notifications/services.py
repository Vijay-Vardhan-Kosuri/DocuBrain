"""Service helper to create in-app and optional email notifications."""
from django.conf import settings
from django.core.mail import send_mail

from apps.notifications.models import Notification, NotificationPreference


def create_notification(
    user,
    title: str,
    message: str,
    category: str = "processing",
    link: str = "",
) -> Notification | None:
    if not user:
        return None
    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    if not prefs.in_app_enabled:
        return None
    notif = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        category=category,
        link=link,
    )
    should_email = (
        (category == "security" and prefs.email_on_security)
        or (category == "collaboration" and prefs.email_on_share)
        or (category in ("processing", "error") and prefs.email_on_processing)
    )
    if should_email:
        send_mail(
            subject=f"[DocuBrain] {title}",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True,
        )
    return notif
