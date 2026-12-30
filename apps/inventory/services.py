from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit_logs.services import create_audit_log
from apps.authorization.services import has_business_permission

from .models import InventoryItem, InventoryMovement


@transaction.atomic
def adjust_inventory(*, business, user, inventory_item_id, quantity_delta, reason, request=None):
    if not has_business_permission(user, business, "inventory.adjust"):
        raise PermissionDenied("Not authorized to adjust inventory.")
    item = InventoryItem.objects.select_for_update().get(pk=inventory_item_id, business=business)
    previous = item.quantity_on_hand
    new_quantity = previous + quantity_delta
    if new_quantity < 0:
        raise ValidationError({"quantity_delta": "Adjustment would make stock negative."})
    if new_quantity - item.quantity_reserved < 0:
        raise ValidationError({"quantity_delta": "Adjustment would make available stock negative."})
    item.quantity_on_hand = new_quantity
    item.save(update_fields=["quantity_on_hand", "updated_at"])
    movement = InventoryMovement.objects.create(
        business=business,
        inventory_item=item,
        movement_type=InventoryMovement.MovementType.ADJUSTMENT,
        quantity_delta=quantity_delta,
        previous_quantity=previous,
        new_quantity=new_quantity,
        reason=reason,
        performed_by=user,
    )
    create_audit_log(
        actor=user,
        business=business,
        action="inventory.adjusted",
        target=movement,
        previous={"quantity_on_hand": previous},
        new={"quantity_on_hand": new_quantity, "quantity_delta": quantity_delta},
        request=request,
    )
    return item
