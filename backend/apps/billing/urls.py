"""SubscriptionPlan and OrganizationQuota models and views."""
from django.db import models
from django.urls import path
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from common.models import UUIDModel
from permissions.base import HasRBACPermission


class OrganizationSubscription(UUIDModel):
    PLAN_CHOICES = [("free", "Free"), ("pro", "Pro"), ("enterprise", "Enterprise")]

    organization = models.OneToOneField(
        "organizations.Organization", on_delete=models.CASCADE, related_name="subscription"
    )
    plan_name = models.CharField(max_length=32, choices=PLAN_CHOICES, default="enterprise")
    monthly_token_limit = models.PositiveIntegerField(default=5000000)
    storage_limit_gb = models.PositiveIntegerField(default=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "billing_subscription"


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrganizationSubscription
        fields = ["id", "organization", "plan_name", "monthly_token_limit", "storage_limit_gb", "is_active"]


class BillingOverviewView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRBACPermission]
    required_permission = "billing.manage"

    def get(self, request):
        subs = OrganizationSubscription.objects.all()
        if not request.user.is_super_admin:
            org_ids = request.user.organization_memberships.values_list("organization_id", flat=True)
            subs = subs.filter(organization_id__in=org_ids)
        return Response(SubscriptionSerializer(subs, many=True).data)


urlpatterns = [path("overview/", BillingOverviewView.as_view(), name="billing-overview")]
