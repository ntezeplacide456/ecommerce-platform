from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import User
from apps.businesses.models import Business
from apps.businesses.services import register_business
from apps.coupons.models import Coupon
from apps.pricing.services import PricingService
from apps.products.models import Product
from apps.promotions.models import Promotion
from apps.variants.models import ProductVariant


@pytest.fixture
def priced_catalog(db):
    call_command("seed_permissions")
    owner = User.objects.create_user(
        email="pricing-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=owner,
        data={
            "name": "Pricing Shop",
            "contact_email": "pricing@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    business.approval_status = Business.ApprovalStatus.APPROVED
    business.publication_status = Business.PublicationStatus.PUBLISHED
    business.save(update_fields=["approval_status", "publication_status"])
    product = Product.objects.create(
        business=business,
        name="Gift",
        slug="gift",
        base_price=Decimal("10000"),
        currency="RWF",
        publication_status=Product.PublicationStatus.PUBLISHED,
        created_by=owner,
        updated_by=owner,
    )
    variant = ProductVariant.objects.create(
        product=product,
        sku="GIFT-LARGE",
        price_adjustment=Decimal("2500"),
    )
    return owner, business, product, variant


@pytest.mark.django_db
def test_explicit_variant_price(priced_catalog):
    _, business, product, variant = priced_catalog
    variant.explicit_price = Decimal("12500")
    variant.save(update_fields=["explicit_price"])
    resolved, adjustment = PricingService.resolve_unit_price(
        product=product,
        variant=variant,
    )
    assert resolved == Decimal("12500")
    assert adjustment == Decimal("0")


@pytest.mark.django_db
def test_variant_adjustment_and_quantity(priced_catalog):
    _, business, product, variant = priced_catalog
    result = PricingService.calculate_price(
        business=business,
        product=product,
        variant=variant,
        quantity=2,
    )
    assert result.resolved_unit_price == Decimal("12500")
    assert result.subtotal == Decimal("25000")
    assert result.final_total == Decimal("25000")


@pytest.mark.django_db
def test_percentage_promotion(priced_catalog):
    owner, business, product, variant = priced_catalog
    now = timezone.now()
    promotion = Promotion.objects.create(
        business=business,
        name="Valentine",
        promotion_type=Promotion.PromotionType.PRODUCT,
        discount_type=Promotion.DiscountType.PERCENTAGE,
        discount_value=Decimal("20"),
        starts_at=now - timezone.timedelta(days=1),
        ends_at=now + timezone.timedelta(days=1),
        status=Promotion.Status.ACTIVE,
        created_by=owner,
        updated_by=owner,
    )
    promotion.product_targets.create(product=product)
    result = PricingService.calculate_price(
        business=business,
        product=product,
        variant=variant,
        quantity=1,
    )
    assert result.total_discount == Decimal("2500")
    assert result.final_total == Decimal("10000")


@pytest.mark.django_db
def test_expired_promotion_does_not_apply(priced_catalog):
    owner, business, product, variant = priced_catalog
    now = timezone.now()
    promotion = Promotion.objects.create(
        business=business,
        name="Expired",
        promotion_type=Promotion.PromotionType.PRODUCT,
        discount_type=Promotion.DiscountType.PERCENTAGE,
        discount_value=Decimal("50"),
        starts_at=now - timezone.timedelta(days=2),
        ends_at=now - timezone.timedelta(days=1),
        status=Promotion.Status.ACTIVE,
        created_by=owner,
        updated_by=owner,
    )
    promotion.product_targets.create(product=product)
    result = PricingService.calculate_price(
        business=business,
        product=product,
        variant=variant,
        quantity=1,
    )
    assert result.total_discount == Decimal("0")


@pytest.mark.django_db
def test_coupon_preview_does_not_create_redemption(priced_catalog):
    owner, business, product, variant = priced_catalog
    now = timezone.now()
    promotion = Promotion.objects.create(
        business=business,
        name="Coupon Promotion",
        promotion_type=Promotion.PromotionType.PRODUCT,
        discount_type=Promotion.DiscountType.FIXED_AMOUNT,
        discount_value=Decimal("1000"),
        starts_at=now - timezone.timedelta(hours=1),
        ends_at=now + timezone.timedelta(hours=1),
        status=Promotion.Status.ACTIVE,
        created_by=owner,
        updated_by=owner,
    )
    promotion.product_targets.create(product=product)
    coupon = Coupon.objects.create(
        business=business,
        promotion=promotion,
        code="VALENTINE20",
        starts_at=now - timezone.timedelta(hours=1),
        ends_at=now + timezone.timedelta(hours=1),
    )
    result = PricingService.calculate_price(
        business=business,
        product=product,
        variant=variant,
        quantity=1,
        coupon_code=coupon.normalized_code,
    )
    assert result.final_total == Decimal("11500")
    assert coupon.redemptions.count() == 0
