from django.core.cache import cache
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import create_audit_log
from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record

from .models import Campaign
from .serializers import CampaignSerializer


class CampaignListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "campaign.view"):
            raise PermissionDenied("Not authorized.")
        return Response(
            CampaignSerializer(
                Campaign.objects.filter(business=business).order_by("-created_at"), many=True
            ).data
        )

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "campaign.create"):
            raise PermissionDenied("Not authorized.")
        key = request.headers.get("Idempotency-Key")
        record = (
            get_or_create_idempotency_record(
                request=request, business=business, key=key, payload=request.data
            )
            if key
            else None
        )
        if record and record.status == "COMPLETED":
            return Response(record.response_body, status=record.response_status)
        serializer = CampaignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        campaign = Campaign.objects.create(
            business=business,
            created_by=request.user,
            status=Campaign.Status.DRAFT,
            **serializer.validated_data,
        )
        create_audit_log(
            actor=request.user,
            business=business,
            action="campaign.created",
            target=campaign,
            new={"name": campaign.name},
            request=request,
        )
        transaction.on_commit(lambda: cache.delete(f"pricing:business:{business.id}:v1"))
        body = CampaignSerializer(campaign).data
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)


class CampaignDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id, campaign_id):
        business = get_object_or_404(Business, pk=business_id)
        campaign = get_object_or_404(Campaign, pk=campaign_id, business=business)
        if not has_business_permission(request.user, business, "campaign.update"):
            raise PermissionDenied("Not authorized.")
        serializer = CampaignSerializer(campaign, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous = {"name": campaign.name, "status": campaign.status}
        serializer.save()
        create_audit_log(
            actor=request.user,
            business=business,
            action="campaign.updated",
            target=campaign,
            previous=previous,
            new={"name": campaign.name, "status": campaign.status},
            request=request,
        )
        return Response(CampaignSerializer(campaign).data)


class CampaignTransitionView(APIView):
    permission_classes = [IsAuthenticated]
    target_status = None
    permission_code = None

    @transaction.atomic
    def post(self, request, business_id, campaign_id):
        business = get_object_or_404(Business, pk=business_id)
        campaign = Campaign.objects.select_for_update().get(pk=campaign_id, business=business)
        if not has_business_permission(request.user, business, self.permission_code):
            raise PermissionDenied("Not authorized.")
        now = timezone.now()
        if self.target_status == Campaign.Status.ACTIVE:
            if (
                business.approval_status != Business.ApprovalStatus.APPROVED
                or business.publication_status != Business.PublicationStatus.PUBLISHED
            ):
                raise ValidationError(
                    {"detail": "Business is not eligible for campaign activation."}
                )
            if now >= campaign.ends_at:
                raise ValidationError({"detail": "Campaign has already ended."})
            incompatible = campaign.promotions.exclude(
                starts_at__gte=campaign.starts_at,
                ends_at__lte=campaign.ends_at,
            ).exists()
            if incompatible:
                raise ValidationError({"detail": "A promotion falls outside the campaign dates."})
        previous = campaign.status
        campaign.status = self.target_status
        campaign.save(update_fields=["status", "updated_at"])
        create_audit_log(
            actor=request.user,
            business=business,
            action=f"campaign.{self.target_status.lower()}",
            target=campaign,
            previous={"status": previous},
            new={"status": campaign.status},
            request=request,
        )
        transaction.on_commit(lambda: cache.delete(f"pricing:business:{business.id}:v1"))
        return Response(CampaignSerializer(campaign).data)


class CampaignActivateView(CampaignTransitionView):
    target_status = Campaign.Status.ACTIVE
    permission_code = "campaign.activate"


class CampaignPauseView(CampaignTransitionView):
    target_status = Campaign.Status.PAUSED
    permission_code = "campaign.pause"


class CampaignCancelView(CampaignTransitionView):
    target_status = Campaign.Status.CANCELLED
    permission_code = "campaign.cancel"
