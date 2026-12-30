from django.core.cache import cache
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import create_audit_log
from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record

from .models import Coupon
from .serializers import CouponSerializer


class CouponListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "coupon.view"):
            raise PermissionDenied("Not authorized.")
        return Response(
            CouponSerializer(
                Coupon.objects.filter(business=business).order_by("-created_at"), many=True
            ).data
        )

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "coupon.create"):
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
        serializer = CouponSerializer(data=request.data, context={"business": business})
        serializer.is_valid(raise_exception=True)
        coupon = Coupon.objects.create(business=business, **serializer.validated_data)
        create_audit_log(
            actor=request.user,
            business=business,
            action="coupon.created",
            target=coupon,
            new={"code": coupon.normalized_code},
            request=request,
        )
        transaction.on_commit(lambda: cache.delete(f"pricing:business:{business.id}:v1"))
        body = CouponSerializer(coupon).data
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)


class CouponDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id, coupon_id):
        business = get_object_or_404(Business, pk=business_id)
        coupon = get_object_or_404(Coupon, pk=coupon_id, business=business)
        if not has_business_permission(request.user, business, "coupon.update"):
            raise PermissionDenied("Not authorized.")
        serializer = CouponSerializer(
            coupon, data=request.data, partial=True, context={"business": business}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        create_audit_log(
            actor=request.user,
            business=business,
            action="coupon.updated",
            target=coupon,
            new={"code": coupon.normalized_code},
            request=request,
        )
        return Response(CouponSerializer(coupon).data)


class CouponDeactivateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id, coupon_id):
        business = get_object_or_404(Business, pk=business_id)
        coupon = get_object_or_404(Coupon, pk=coupon_id, business=business)
        if not has_business_permission(request.user, business, "coupon.deactivate"):
            raise PermissionDenied("Not authorized.")
        coupon.is_active = False
        coupon.save(update_fields=["is_active", "updated_at"])
        create_audit_log(
            actor=request.user,
            business=business,
            action="coupon.deactivated",
            target=coupon,
            new={"is_active": False},
            request=request,
        )
        return Response(CouponSerializer(coupon).data)
