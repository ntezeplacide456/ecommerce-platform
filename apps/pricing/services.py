from decimal import Decimal

from django.utils import timezone

from apps.businesses.models import Business
from apps.coupons.models import Coupon, CouponRedemption
from apps.products.models import Product
from apps.promotions.models import Promotion

from .currency import round_money
from .results import AppliedDiscount, PricingResult


class PromotionEligibilityService:
    @staticmethod
    def evaluate(promotion, *, business, product, variant, quantity, subtotal, customer, now):
        if promotion.business_id != business.id:
            return {"eligible": False, "reason_code": "BUSINESS_MISMATCH"}
        if promotion.status not in (
            Promotion.Status.ACTIVE,
            Promotion.Status.SCHEDULED,
        ):
            return {"eligible": False, "reason_code": "PROMOTION_NOT_ACTIVE"}
        if promotion.status == Promotion.Status.SCHEDULED and now < promotion.starts_at:
            return {"eligible": False, "reason_code": "PROMOTION_NOT_STARTED"}
        if not (promotion.starts_at <= now < promotion.ends_at):
            return {"eligible": False, "reason_code": "PROMOTION_OUTSIDE_WINDOW"}
        if business.approval_status != Business.ApprovalStatus.APPROVED:
            return {"eligible": False, "reason_code": "BUSINESS_NOT_APPROVED"}
        if business.publication_status != Business.PublicationStatus.PUBLISHED:
            return {"eligible": False, "reason_code": "BUSINESS_NOT_PUBLISHED"}
        if product.publication_status != Product.PublicationStatus.PUBLISHED:
            return {"eligible": False, "reason_code": "PRODUCT_NOT_PUBLISHED"}
        if subtotal < promotion.minimum_subtotal:
            return {"eligible": False, "reason_code": "MINIMUM_SUBTOTAL_NOT_MET"}
        if promotion.promotion_type == Promotion.PromotionType.PRODUCT:
            if not promotion.product_targets.filter(product=product).exists():
                return {"eligible": False, "reason_code": "PRODUCT_NOT_ELIGIBLE"}
        if promotion.promotion_type == Promotion.PromotionType.VARIANT:
            if variant is None or not promotion.variant_targets.filter(variant=variant).exists():
                return {"eligible": False, "reason_code": "VARIANT_NOT_ELIGIBLE"}
        if promotion.promotion_type == Promotion.PromotionType.CATEGORY:
            category_ids = set(product.category_links.values_list("category_id", flat=True))
            eligible_ids = set(promotion.category_targets.values_list("category_id", flat=True))
            if not category_ids.intersection(eligible_ids):
                return {"eligible": False, "reason_code": "CATEGORY_NOT_ELIGIBLE"}
        if promotion.promotion_type == Promotion.PromotionType.CUSTOMER_SPECIFIC:
            if (
                customer is None
                or not promotion.customer_targets.filter(customer=customer).exists()
            ):
                return {"eligible": False, "reason_code": "CUSTOMER_NOT_ELIGIBLE"}
        if promotion.promotion_type == Promotion.PromotionType.FIRST_PURCHASE:
            return {"eligible": False, "reason_code": "FIRST_PURCHASE_NOT_SUPPORTED"}
        if promotion.promotion_type == Promotion.PromotionType.QUANTITY_BASED:
            if quantity < promotion.quantity_minimum:
                return {"eligible": False, "reason_code": "QUANTITY_NOT_ELIGIBLE"}
        return {"eligible": True, "reason_code": None}


class CouponService:
    @staticmethod
    def normalize_code(code):
        return (code or "").strip().upper()

    @classmethod
    def validate_coupon(cls, *, business, code, customer, pricing_context, now=None):
        now = now or timezone.now()
        normalized = cls.normalize_code(code)
        coupon = (
            Coupon.objects.select_related("promotion")
            .filter(
                business=business,
                normalized_code=normalized,
                is_active=True,
            )
            .first()
        )
        if not coupon:
            return {"valid": False, "reason_code": "COUPON_NOT_FOUND"}
        if not (coupon.starts_at <= now < coupon.ends_at):
            return {"valid": False, "reason_code": "COUPON_OUTSIDE_WINDOW"}
        if pricing_context["subtotal"] < coupon.minimum_subtotal:
            return {"valid": False, "reason_code": "COUPON_MINIMUM_NOT_MET"}
        eligibility = PromotionEligibilityService.evaluate(
            coupon.promotion,
            business=business,
            product=pricing_context["product"],
            variant=pricing_context["variant"],
            quantity=pricing_context["quantity"],
            subtotal=pricing_context["subtotal"],
            customer=customer,
            now=now,
        )
        if not eligibility["eligible"]:
            return {"valid": False, "reason_code": eligibility["reason_code"]}
        if coupon.usage_limit is not None:
            committed_usage = CouponRedemption.objects.filter(
                coupon=coupon,
                status=CouponRedemption.Status.COMMITTED,
            ).count()
            if committed_usage >= coupon.usage_limit:
                return {"valid": False, "reason_code": "COUPON_USAGE_LIMIT"}
        if customer is not None and coupon.usage_limit_per_customer is not None:
            customer_usage = CouponRedemption.objects.filter(
                coupon=coupon,
                customer=customer,
                status=CouponRedemption.Status.COMMITTED,
            ).count()
            if customer_usage >= coupon.usage_limit_per_customer:
                return {"valid": False, "reason_code": "COUPON_CUSTOMER_USAGE_LIMIT"}
        return {"valid": True, "reason_code": None, "coupon": coupon}


class PricingService:
    @staticmethod
    def resolve_unit_price(*, product, variant):
        if product.product_type == Product.ProductType.VARIABLE and variant is None:
            raise ValueError("A purchasable variant is required for a variable product.")
        if variant is not None:
            if variant.product_id != product.id:
                raise ValueError("Variant does not belong to product.")
            if not variant.is_active:
                raise ValueError("Variant is not active.")
            if variant.explicit_price is not None:
                return round_money(variant.explicit_price, product.currency), Decimal("0")
            adjustment = round_money(variant.price_adjustment, product.currency)
            resolved = round_money(product.base_price + adjustment, product.currency)
            if resolved < 0:
                raise ValueError("Resolved price cannot be negative.")
            return resolved, adjustment
        resolved = round_money(product.base_price, product.currency)
        if resolved < 0:
            raise ValueError("Resolved price cannot be negative.")
        return resolved, Decimal("0")

    @classmethod
    def calculate_price(
        cls,
        *,
        business,
        product,
        variant=None,
        quantity=1,
        customer=None,
        coupon_code=None,
        now=None,
    ):
        now = now or timezone.now()
        if quantity < 1:
            raise ValueError("Quantity must be at least one.")
        if product.business_id != business.id:
            raise ValueError("Product does not belong to business.")
        if business.approval_status != Business.ApprovalStatus.APPROVED:
            raise ValueError("Business is not approved.")
        base_unit_price = round_money(product.base_price, product.currency)
        resolved_unit_price, variant_adjustment = cls.resolve_unit_price(
            product=product,
            variant=variant,
        )
        subtotal = round_money(resolved_unit_price * quantity, product.currency)
        context = {
            "product": product,
            "variant": variant,
            "quantity": quantity,
            "subtotal": subtotal,
        }

        eligible = []
        for promotion in (
            Promotion.objects.filter(
                business=business,
                status__in=[Promotion.Status.ACTIVE, Promotion.Status.SCHEDULED],
            )
            .select_related("campaign")
            .order_by("priority", "id")
        ):
            eligibility = PromotionEligibilityService.evaluate(
                promotion,
                business=business,
                product=product,
                variant=variant,
                quantity=quantity,
                subtotal=subtotal,
                customer=customer,
                now=now,
            )
            if eligibility["eligible"]:
                eligible.append(promotion)

        coupon_discount = None
        if coupon_code:
            coupon_result = CouponService.validate_coupon(
                business=business,
                code=coupon_code,
                customer=customer,
                pricing_context=context,
                now=now,
            )
            if coupon_result["valid"]:
                coupon = coupon_result["coupon"]
                if coupon.promotion not in eligible:
                    eligible.append(coupon.promotion)
                coupon_discount = coupon

        candidates = []
        remaining = subtotal
        for promotion in eligible:
            amount = cls._discount_amount(
                promotion,
                original_subtotal=subtotal,
                remaining_subtotal=remaining,
                quantity=quantity,
            )
            if amount > 0:
                candidates.append(
                    (
                        promotion,
                        round_money(min(amount, remaining), product.currency),
                    )
                )

        candidates.sort(key=lambda item: (item[0].priority, -item[1], str(item[0].id)))
        exclusive = any(
            promotion.stacking_policy == Promotion.StackingPolicy.EXCLUSIVE
            for promotion, _ in candidates
        )
        if exclusive:
            selected = [candidates[0]]
        else:
            best_only = [
                item
                for item in candidates
                if item[0].stacking_policy == Promotion.StackingPolicy.BEST_DISCOUNT
            ]
            if best_only:
                selected = [
                    max(best_only, key=lambda item: (item[1], -item[0].priority, str(item[0].id)))
                ]
            else:
                selected = candidates

        applied = []
        total_discount = Decimal("0")
        for promotion, amount in selected:
            amount = round_money(min(amount, subtotal - total_discount), product.currency)
            if amount <= 0:
                continue
            code = (
                coupon_discount.normalized_code
                if coupon_discount and coupon_discount.promotion_id == promotion.id
                else str(promotion.id)
            )
            applied.append(
                AppliedDiscount(
                    code=code,
                    name=promotion.name,
                    discount_type=promotion.discount_type,
                    amount=amount,
                )
            )
            total_discount += amount

        total_discount = round_money(min(total_discount, subtotal), product.currency)
        final_total = round_money(max(subtotal - total_discount, Decimal("0")), product.currency)
        return PricingResult(
            business_id=business.id,
            product_id=product.id,
            variant_id=variant.id if variant else None,
            currency=product.currency,
            quantity=quantity,
            base_unit_price=base_unit_price,
            variant_adjustment=variant_adjustment,
            resolved_unit_price=resolved_unit_price,
            subtotal=subtotal,
            applied_discounts=tuple(applied),
            total_discount=total_discount,
            final_total=final_total,
            calculated_at=timezone.now().isoformat(),
        )

    @staticmethod
    def _discount_amount(promotion, *, original_subtotal, remaining_subtotal, quantity):
        value = promotion.discount_value
        if promotion.discount_type == Promotion.DiscountType.PERCENTAGE:
            amount = original_subtotal * value / Decimal("100")
        elif promotion.discount_type == Promotion.DiscountType.FIXED_AMOUNT:
            amount = value
            if promotion.promotion_type == Promotion.PromotionType.QUANTITY_BASED:
                steps = quantity // max(promotion.quantity_step, 1)
                amount = value * steps
        elif promotion.discount_type == Promotion.DiscountType.FIXED_PRICE:
            amount = original_subtotal - value
        else:
            amount = Decimal("0")
        if promotion.maximum_discount is not None:
            amount = min(amount, promotion.maximum_discount)
        return max(Decimal("0"), amount)
