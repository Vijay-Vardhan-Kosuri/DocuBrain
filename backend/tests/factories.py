"""Factory Boy factories for DocuBrain models."""
import factory
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.accounts.models import User, UserProfile
from apps.organizations.models import Organization, OrganizationMembership
from apps.workspaces.models import Workspace, WorkspaceMembership


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"user{n}@docubrain.test")
    full_name = factory.Sequence(lambda n: f"Test User {n}")
    is_email_verified = True
    is_active = True

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        raw = extracted or "StrongPass123!"
        self.set_password(raw)
        if create:
            self.save()

    @factory.post_generation
    def profile(self, create, extracted, **kwargs):
        if create:
            UserProfile.objects.get_or_create(user=self)


class OrganizationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Organization

    name = factory.Sequence(lambda n: f"Organization {n}")
    owner = factory.SubFactory(UserFactory)

    @factory.post_generation
    def add_owner_membership(self, create, extracted, **kwargs):
        if create:
            OrganizationMembership.objects.get_or_create(
                organization=self, user=self.owner, defaults={"is_admin": True}
            )


class WorkspaceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Workspace

    organization = factory.SubFactory(OrganizationFactory)
    name = factory.Sequence(lambda n: f"Workspace {n}")
    created_by = factory.LazyAttribute(lambda o: o.organization.owner)

    @factory.post_generation
    def add_creator_membership(self, create, extracted, **kwargs):
        if create:
            WorkspaceMembership.objects.get_or_create(
                workspace=self, user=self.created_by, defaults={"role_label": "manager"}
            )


def make_uploaded_file(name: str = "sample.txt", content: bytes = b"DocuBrain sample document text."):
    return SimpleUploadedFile(name, content, content_type="text/plain")
