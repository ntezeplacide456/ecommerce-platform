# from django.db import transaction
# from django.utils import timezone
# from django.utils.text import slugify
# from rest_framework.exceptions import PermissionDenied, ValidationError

# from apps.audit_logs.services import create_audit_log
# from apps.authorization.seed import ensure_business_roles
# from apps.memberships.models import BusinessMembership
# from apps.notifications.models import Notification
# from apps.notifications.tasks import publish_notification

# from .models import Business


# def unique_business_slug(name):
#     base = slugify(name)[:210] or "business"
#     candidate = base
#     suffix = 2
#     while Business.objects.filter(slug=candidate).exists():
#         candidate = f"{base}-{suffix}"
#         suffix += 1
#     return candidate


# @transaction.atomic
# def register_business(*, user, data, request=None):
#     if not user.is_active or not user.email_verified:
#         raise PermissionDenied("A verified active email is required.")
#     slug = unique_business_slug(data["name"])
#     business = Business.objects.create(owner=user, slug=slug, **data)
#     roles = ensure_business_roles(business)
#     BusinessMembership.objects.create(
#         business=business,
#         user=user,
#         role=roles["BUSINESS_OWNER"],
#         status=BusinessMembership.Status.ACTIVE,
#         invited_by=None,
#         joined_at=timezone.now(),
#     )
#     create_audit_log(
#         actor=user,
#         business=business,
#         action="business.registered",
#         target=business,
#         new={"approval_status": business.approval_status},
#         request=request,
#     )
#     return business


# @transaction.atomic
# def submit_business(*, user, business, request=None):
#     membership = (
#         BusinessMembership.objects.select_for_update()
#         .filter(
#             business=business,
#             user=user,
#             status=BusinessMembership.Status.ACTIVE,
#             role__permissions__code="business.update",
#         )
#         .distinct()
#         .first()
#     )
#     if not membership:
#         raise PermissionDenied("Only authorized business members may submit this business.")
#     if business.approval_status != Business.ApprovalStatus.DRAFT:
#         raise ValidationError({"detail": "Only draft businesses can be submitted."})
#     previous = {"approval_status": business.approval_status}
#     business.approval_status = Business.ApprovalStatus.PENDING
#     business.submitted_at = timezone.now()
#     business.save(update_fields=["approval_status", "submitted_at", "updated_at"])
#     create_audit_log(
#         actor=user,
#         business=business,
#         action="business.submitted",
#         target=business,
#         previous=previous,
#         new={"approval_status": business.approval_status},
#         request=request,
#     )
#     return business


# @transaction.atomic
# def transition_business(*, reviewer, business, target_status, reason="", request=None):
#     business = Business.objects.select_for_update().select_related("owner").get(pk=business.pk)
#     previous = {
#         "approval_status": business.approval_status,
#         "publication_status": business.publication_status,
#     }
#     allowed = {
#         "approve": {
#             Business.ApprovalStatus.PENDING: Business.ApprovalStatus.APPROVED,
#         },
#         "reject": {
#             Business.ApprovalStatus.PENDING: Business.ApprovalStatus.REJECTED,
#         },
#         "suspend": {
#             Business.ApprovalStatus.APPROVED: Business.ApprovalStatus.SUSPENDED,
#         },
#         "reinstate": {
#             Business.ApprovalStatus.SUSPENDED: Business.ApprovalStatus.APPROVED,
#         },
#     }
#     next_status = allowed.get(target_status, {}).get(business.approval_status)
#     if next_status is None:
#         raise ValidationError({"detail": "Invalid business state transition."})
#     business.approval_status = next_status
#     business.reviewed_at = timezone.now()
#     business.reviewed_by = reviewer
#     if target_status == "reject":
#         business.rejection_reason = reason
#     if target_status == "suspend":
#         business.publication_status = Business.PublicationStatus.UNPUBLISHED
#         business.suspended_at = timezone.now()
#         business.suspension_reason = reason
#     if target_status == "reinstate":
#         business.suspended_at = None
#         business.suspension_reason = ""
#     business.save()
#     create_audit_log(
#         actor=reviewer,
#         business=business,
#         action=f"business.{target_status}",
#         target=business,
#         previous=previous,
#         new={
#             "approval_status": business.approval_status,
#             "publication_status": business.publication_status,
#             "reason": reason,
#         },
#         request=request,
#     )
#     Notification.objects.create(
#         recipient=business.owner,
#         type=f"business.{target_status}",
#         title=f"Business {target_status}",
#         message=f"{business.name} status changed to {business.approval_status}.",
#     )
#     transaction.on_commit(
#         lambda: publish_notification.delay(
#             str(business.owner_id),
#             {
#                 "type": "notification",
#                 "title": f"Business {target_status}",
#                 "message": f"{business.name} status changed to {business.approval_status}.",
#             },
#         )
#     )
#     return business


# @transaction.atomic
# def set_publication(*, user, business, publish, request=None):
#     membership = (
#         BusinessMembership.objects.select_for_update()
#         .filter(
#             business=business,
#             user=user,
#             status=BusinessMembership.Status.ACTIVE,
#             role__permissions__code="business.publish" if publish else "business.unpublish",
#         )
#         .distinct()
#         .exists()
#     )
#     if not membership:
#         raise PermissionDenied("Only authorized business members may change publication.")
#     if publish and business.approval_status != Business.ApprovalStatus.APPROVED:
#         raise ValidationError({"detail": "Only approved businesses can be published."})
#     previous = business.publication_status
#     business.publication_status = (
#         Business.PublicationStatus.PUBLISHED if publish else Business.PublicationStatus.UNPUBLISHED
#     )
#     business.save(update_fields=["publication_status", "updated_at"])
#     create_audit_log(
#         actor=user,
#         business=business,
#         action="business.published" if publish else "business.unpublished",
#         target=business,
#         previous={"publication_status": previous},
#         new={"publication_status": business.publication_status},
#         request=request,
#     )
#     return business
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit_logs.services import create_audit_log
from apps.authorization.seed import ensure_business_roles
from apps.memberships.models import BusinessMembership
from apps.notifications.models import Notification
from apps.notifications.tasks import publish_notification

from .models import Business


def unique_business_slug(name):
    base = slugify(name)[:210] or "business"
    candidate = base
    suffix = 2
    while Business.objects.filter(slug=candidate).exists():
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def _get_authorized_membership(*, user, business, permission_code, lock=False):
    # Resolve the membership ID without DISTINCT/FOR UPDATE so PostgreSQL never
    # rejects locking a joined M2M query.
    membership_id = (
        BusinessMembership.objects.filter(
            business=business,
            user=user,
            status=BusinessMembership.Status.ACTIVE,
            role__permissions__code=permission_code,
        )
        .order_by("id")
        .values_list("id", flat=True)
        .first()
    )
    if not membership_id:
        return None

    qs = BusinessMembership.objects.filter(pk=membership_id)
    if lock:
        qs = qs.select_for_update()
    return qs.first()


@transaction.atomic
def register_business(*, user, data, request=None):
    if not user.is_active or not user.email_verified:
        raise PermissionDenied("A verified active email is required.")
    slug = unique_business_slug(data["name"])
    business = Business.objects.create(owner=user, slug=slug, **data)
    roles = ensure_business_roles(business)
    BusinessMembership.objects.create(
        business=business,
        user=user,
        role=roles["BUSINESS_OWNER"],
        status=BusinessMembership.Status.ACTIVE,
        invited_by=None,
        joined_at=timezone.now(),
    )
    create_audit_log(
        actor=user,
        business=business,
        action="business.registered",
        target=business,
        new={"approval_status": business.approval_status},
        request=request,
    )
    return business


@transaction.atomic
def submit_business(*, user, business, request=None):
    membership = _get_authorized_membership(
        user=user,
        business=business,
        permission_code="business.update",
        lock=True,
    )
    if not membership:
        raise PermissionDenied("Only authorized business members may submit this business.")
    business = Business.objects.select_for_update().get(pk=business.pk)
    if business.approval_status != Business.ApprovalStatus.DRAFT:
        raise ValidationError({"detail": "Only draft businesses can be submitted."})
    previous = {"approval_status": business.approval_status}
    business.approval_status = Business.ApprovalStatus.PENDING
    business.submitted_at = timezone.now()
    business.save(update_fields=["approval_status", "submitted_at", "updated_at"])
    create_audit_log(
        actor=user,
        business=business,
        action="business.submitted",
        target=business,
        previous=previous,
        new={"approval_status": business.approval_status},
        request=request,
    )
    return business


@transaction.atomic
def transition_business(*, reviewer, business, target_status, reason="", request=None):
    business = Business.objects.select_for_update().select_related("owner").get(pk=business.pk)
    previous = {
        "approval_status": business.approval_status,
        "publication_status": business.publication_status,
    }
    allowed = {
        "approve": {
            Business.ApprovalStatus.PENDING: Business.ApprovalStatus.APPROVED,
        },
        "reject": {
            Business.ApprovalStatus.PENDING: Business.ApprovalStatus.REJECTED,
        },
        "suspend": {
            Business.ApprovalStatus.APPROVED: Business.ApprovalStatus.SUSPENDED,
        },
        "reinstate": {
            Business.ApprovalStatus.SUSPENDED: Business.ApprovalStatus.APPROVED,
        },
    }
    next_status = allowed.get(target_status, {}).get(business.approval_status)
    if next_status is None:
        raise ValidationError({"detail": "Invalid business state transition."})
    business.approval_status = next_status
    business.reviewed_at = timezone.now()
    business.reviewed_by = reviewer
    if target_status == "reject":
        business.rejection_reason = reason
    if target_status == "suspend":
        business.publication_status = Business.PublicationStatus.UNPUBLISHED
        business.suspended_at = timezone.now()
        business.suspension_reason = reason
    if target_status == "reinstate":
        business.suspended_at = None
        business.suspension_reason = ""
    business.save()
    create_audit_log(
        actor=reviewer,
        business=business,
        action=f"business.{target_status}",
        target=business,
        previous=previous,
        new={
            "approval_status": business.approval_status,
            "publication_status": business.publication_status,
            "reason": reason,
        },
        request=request,
    )
    Notification.objects.create(
        recipient=business.owner,
        type=f"business.{target_status}",
        title=f"Business {target_status}",
        message=f"{business.name} status changed to {business.approval_status}.",
    )
    transaction.on_commit(
        lambda: publish_notification.delay(
            str(business.owner_id),
            {
                "type": "notification",
                "title": f"Business {target_status}",
                "message": f"{business.name} status changed to {business.approval_status}.",
            },
        )
    )
    return business


@transaction.atomic
def set_publication(*, user, business, publish, request=None):
    permission_code = "business.publish" if publish else "business.unpublish"
    membership = _get_authorized_membership(
        user=user,
        business=business,
        permission_code=permission_code,
        lock=True,
    )
    if not membership:
        raise PermissionDenied("Only authorized business members may change publication.")
    business = Business.objects.select_for_update().get(pk=business.pk)
    if publish and business.approval_status != Business.ApprovalStatus.APPROVED:
        raise ValidationError({"detail": "Only approved businesses can be published."})
    previous = business.publication_status
    business.publication_status = (
        Business.PublicationStatus.PUBLISHED if publish else Business.PublicationStatus.UNPUBLISHED
    )
    business.save(update_fields=["publication_status", "updated_at"])
    create_audit_log(
        actor=user,
        business=business,
        action="business.published" if publish else "business.unpublished",
        target=business,
        previous={"publication_status": previous},
        new={"publication_status": business.publication_status},
        request=request,
    )
    return business