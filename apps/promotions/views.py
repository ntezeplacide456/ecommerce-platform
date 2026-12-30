from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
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
from apps.promotions.models import Promotion

from .serializers import PromotionSerializer


class PromotionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "promotion.view"):
            raise PermissionDenied("Not authorized.")
        return Response(
            PromotionSerializer(
                Promotion.objects.filter(business=business).order_by("-created_at"), many=True
            ).data
        )

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "promotion.create"):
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
        serializer = PromotionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        promotion = Promotion.objects.create(
            business=business,
            created_by=request.user,
            updated_by=request.user,
            status=Promotion.Status.DRAFT,
            **serializer.validated_data,
        )
        create_audit_log(
            actor=request.user,
            business=business,
            action="promotion.created",
            target=promotion,
            new={"name": promotion.name},
            request=request,
        )
        transaction.on_commit(lambda: cache.delete(f"pricing:business:{business.id}:v1"))
        body = PromotionSerializer(promotion).data
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)


class PromotionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id, promotion_id):
        business = get_object_or_404(Business, pk=business_id)
        promotion = get_object_or_404(Promotion, pk=promotion_id, business=business)
        if not has_business_permission(request.user, business, "promotion.view"):
            raise PermissionDenied("Not authorized.")
        return Response(PromotionSerializer(promotion).data)

    def patch(self, request, business_id, promotion_id):
        business = get_object_or_404(Business, pk=business_id)
        promotion = get_object_or_404(Promotion, pk=promotion_id, business=business)
        if not has_business_permission(request.user, business, "promotion.update"):
            raise PermissionDenied("Not authorized.")
        previous = {"status": promotion.status, "discount_value": str(promotion.discount_value)}
        serializer = PromotionSerializer(promotion, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(promotion, field, value)
        promotion.updated_by = request.user
        promotion.save()
        create_audit_log(
            actor=request.user,
            business=business,
            action="promotion.updated",
            target=promotion,
            previous=previous,
            new={"status": promotion.status, "discount_value": str(promotion.discount_value)},
            request=request,
        )
        return Response(PromotionSerializer(promotion).data)


class PromotionTransitionView(APIView):
    permission_classes = [IsAuthenticated]
    target_status = None
    permission_code = None

    @transaction.atomic
    def post(self, request, business_id, promotion_id):
        business = get_object_or_404(Business, pk=business_id)
        promotion = (
            Promotion.objects.select_for_update()
            .select_related("campaign")
            .get(pk=promotion_id, business=business)
        )
        if not has_business_permission(request.user, business, self.permission_code):
            raise PermissionDenied("Not authorized.")
        now = timezone.now()
        if self.target_status == Promotion.Status.ACTIVE:
            if (
                business.approval_status != Business.ApprovalStatus.APPROVED
                or business.publication_status != Business.PublicationStatus.PUBLISHED
            ):
                raise ValidationError(
                    {"detail": "Business is not eligible for promotion activation."}
                )
            if now >= promotion.ends_at:
                raise ValidationError({"detail": "Promotion has already ended."})
            if promotion.campaign and promotion.campaign.status not in (
                "ACTIVE",
                "SCHEDULED",
            ):
                raise ValidationError({"detail": "Promotion campaign is not eligible."})
        previous = promotion.status
        promotion.status = self.target_status
        promotion.updated_by = request.user
        promotion.save(update_fields=["status", "updated_by", "updated_at"])
        create_audit_log(
            actor=request.user,
            business=business,
            action=f"promotion.{self.target_status.lower()}",
            target=promotion,
            previous={"status": previous},
            new={"status": promotion.status},
            request=request,
        )
        transaction.on_commit(lambda: cache.delete(f"pricing:business:{business.id}:v1"))
        transaction.on_commit(
            lambda: async_to_sync(get_channel_layer().group_send)(
                f"business-catalog-{business.id}",
                {
                    "type": "catalog.event",
                    "payload": {"type": f"promotion.{self.target_status.lower()}"},
                },
            )
        )
        return Response(PromotionSerializer(promotion).data)


class PromotionActivateView(PromotionTransitionView):
    target_status = Promotion.Status.ACTIVE
    permission_code = "promotion.activate"


class PromotionPauseView(PromotionTransitionView):
    target_status = Promotion.Status.PAUSED
    permission_code = "promotion.pause"


class PromotionCancelView(PromotionTransitionView):
    target_status = Promotion.Status.CANCELLED
    permission_code = "promotion.cancel"
