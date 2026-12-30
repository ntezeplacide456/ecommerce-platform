from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.businesses.models import Business
from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record

from .services import adjust_inventory


class InventoryAdjustView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        key = request.headers.get("Idempotency-Key")
        record = (
            get_or_create_idempotency_record(
                request=request,
                business=business,
                key=key,
                payload=request.data,
            )
            if key
            else None
        )
        if record and record.status == "COMPLETED":
            return Response(record.response_body, status=record.response_status)
        item = adjust_inventory(
            business=business,
            user=request.user,
            inventory_item_id=request.data.get("inventory_item_id"),
            quantity_delta=int(request.data.get("quantity_delta", 0)),
            reason=request.data.get("reason", "").strip(),
            request=request,
        )
        body = {
            "id": str(item.id),
            "quantity_on_hand": item.quantity_on_hand,
            "quantity_reserved": item.quantity_reserved,
            "quantity_available": item.quantity_available,
        }
        complete_idempotency_record(record, 200, body)
        return Response(body)
