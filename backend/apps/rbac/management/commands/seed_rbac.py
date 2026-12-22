"""Management command to seed default DocuBrain RBAC roles and permissions."""
from django.core.management.base import BaseCommand

from apps.rbac.services import ensure_default_roles_seeded


class Command(BaseCommand):
    help = "Seed default RBAC permissions and the 8 standard DocuBrain roles."

    def handle(self, *args, **options):
        ensure_default_roles_seeded()
        self.stdout.write(self.style.SUCCESS("Successfully seeded DocuBrain RBAC roles and permissions."))
