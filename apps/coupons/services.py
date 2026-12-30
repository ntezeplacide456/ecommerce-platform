from django.db import transaction
from django.utils import timezone

from apps.coupons.models import CouponRedemption


@transaction.atomic
def reserve_coupon(*, coupon, customer, reference):
    existing = (
        CouponRedemption.objects.select_for_update()
        .filter(
            coupon=coupon,
            reference=reference,
        )
        .first()
    )
    if existing:
        return existing
    return CouponRedemption.objects.create(
        business=coupon.business,
        coupon=coupon,
        customer=customer,
        reference=reference,
        status=CouponRedemption.Status.RESERVED,
    )


@transaction.atomic
def commit_coupon_reservation(*, coupon, customer, reference):
    reservation = CouponRedemption.objects.select_for_update().get(
        coupon=coupon,
        customer=customer,
        reference=reference,
        status=CouponRedemption.Status.RESERVED,
    )
    reservation.status = CouponRedemption.Status.COMMITTED
    reservation.committed_at = timezone.now()
    reservation.save(update_fields=["status", "committed_at"])
    return reservation


@transaction.atomic
def release_coupon_reservation(*, coupon, customer, reference):
    reservation = (
        CouponRedemption.objects.select_for_update()
        .filter(
            coupon=coupon,
            customer=customer,
            reference=reference,
            status=CouponRedemption.Status.RESERVED,
        )
        .first()
    )
    if reservation:
        reservation.status = CouponRedemption.Status.RELEASED
        reservation.save(update_fields=["status"])
