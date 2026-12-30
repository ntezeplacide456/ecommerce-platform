from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class AppliedDiscount:
    code: str
    name: str
    discount_type: str
    amount: Decimal

    def to_dict(self):
        return {
            "code": self.code,
            "name": self.name,
            "type": self.discount_type,
            "amount": format(self.amount, "f"),
        }


@dataclass(frozen=True)
class PricingResult:
    business_id: UUID
    product_id: UUID
    variant_id: UUID | None
    currency: str
    quantity: int
    base_unit_price: Decimal
    variant_adjustment: Decimal
    resolved_unit_price: Decimal
    subtotal: Decimal
    applied_discounts: tuple[AppliedDiscount, ...] = field(default_factory=tuple)
    total_discount: Decimal = Decimal("0")
    final_total: Decimal = Decimal("0")
    calculated_at: str = ""
    pricing_version: str = "phase-3-v1"

    def to_dict(self):
        return {
            "currency": self.currency,
            "base_unit_price": format(self.base_unit_price, "f"),
            "variant_adjustment": format(self.variant_adjustment, "f"),
            "resolved_unit_price": format(self.resolved_unit_price, "f"),
            "quantity": self.quantity,
            "subtotal": format(self.subtotal, "f"),
            "discounts": [discount.to_dict() for discount in self.applied_discounts],
            "total_discount": format(self.total_discount, "f"),
            "final_total": format(self.final_total, "f"),
            "pricing_version": self.pricing_version,
        }
