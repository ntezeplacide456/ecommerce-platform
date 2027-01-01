from django.db import transaction
from rest_framework.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.businesses.models import Business
from apps.authorization.services import has_business_permission
from apps.products.models import Product
from apps.variants.models import ProductVariant
from .models import InventoryItem
from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record

from .services import adjust_inventory


class InventoryListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "inventory.view"):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Not authorized to view inventory.")
        items = InventoryItem.objects.filter(business=business).select_related(
            "product", "variant"
        ).order_by("product__name")
        return Response([
            {
                "id": str(item.id),
                "product_id": str(item.product_id),
                "product_name": item.product.name,
                "variant_id": str(item.variant_id) if item.variant_id else None,
                "variant_name": item.variant.name if item.variant_id else None,
                "quantity_on_hand": item.quantity_on_hand,
                "quantity_reserved": item.quantity_reserved,
                "quantity_available": item.quantity_available,
            }
            for item in items
        ])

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


class InventoryInitializeView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "inventory.adjust"):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("Not authorized to initialise inventory.")
        product = get_object_or_404(Product, pk=request.data.get("product_id"), business=business)
        variant_id = request.data.get("variant_id")
        variant = None
        if variant_id:
            variant = get_object_or_404(ProductVariant, pk=variant_id, product=product)
        try:
            quantity = int(request.data.get("quantity_on_hand", 0))
        except (TypeError, ValueError):
            raise ValidationError({"quantity_on_hand": "Enter a valid whole number."}) from None
        if quantity < 0:
            raise ValidationError({"quantity_on_hand": "Stock cannot be negative."})
        lookup = {"business": business, "product": product, "variant": variant}
        item, created = InventoryItem.objects.get_or_create(**lookup)
        if not created:
            raise ValidationError(
                {
                    "detail": "Inventory has already been initialised for this item. Use the adjustment action instead."
                }
            )
        if quantity:
            item = adjust_inventory(
                business=business,
                user=request.user,
                inventory_item_id=item.id,
                quantity_delta=quantity,
                reason=(request.data.get("reason") or "Initial stock").strip(),
                request=request,
            )
        return Response(
            {
                "id": str(item.id),
                "product_id": str(item.product_id),
                "variant_id": str(item.variant_id) if item.variant_id else None,
                "quantity_on_hand": item.quantity_on_hand,
                "quantity_reserved": item.quantity_reserved,
                "quantity_available": item.quantity_available,
            },
            status=201,
        )
