import uuid

from django.conf import settings
from django.db import models


class InventoryItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business", on_delete=models.CASCADE, related_name="inventory_items"
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="inventory_items",
    )
    variant = models.OneToOneField(
        "variants.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="inventory",
    )
    quantity_on_hand = models.PositiveIntegerField(default=0)
    quantity_reserved = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("business", "product"),
                condition=models.Q(variant__isnull=True),
                name="unique_simple_inventory_per_business",
            ),
        ]
        indexes = [
            models.Index(fields=("business", "product"), name="inventory_business_product_idx"),
        ]

    @property
    def quantity_available(self):
        return max(0, self.quantity_on_hand - self.quantity_reserved)


class InventoryMovement(models.Model):
    class MovementType(models.TextChoices):
        INITIAL_STOCK = "INITIAL_STOCK", "Initial stock"
        STOCK_IN = "STOCK_IN", "Stock in"
        STOCK_OUT = "STOCK_OUT", "Stock out"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"
        DAMAGE = "DAMAGE", "Damage"
        RETURN = "RETURN", "Return"
        CORRECTION = "CORRECTION", "Correction"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business", on_delete=models.CASCADE, related_name="inventory_movements"
    )
    inventory_item = models.ForeignKey(
        InventoryItem,
        on_delete=models.CASCADE,
        related_name="movements",
    )
    movement_type = models.CharField(max_length=16, choices=MovementType.choices)
    quantity_delta = models.IntegerField()
    previous_quantity = models.PositiveIntegerField()
    new_quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=500)
    reference = models.CharField(max_length=255, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="inventory_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=("business", "created_at"), name="movement_business_created_idx"),
        ]
