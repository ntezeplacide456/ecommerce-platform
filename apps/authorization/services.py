from django.core.cache import cache

from apps.authorization.models import Permission

from apps.memberships.models import BusinessMembership


def invalidate_business_permissions(user_id, business_id):
    cache.delete(f"biz-permissions:{business_id}:{user_id}")


def invalidate_business_role_permissions(role):
    """Invalidate cached access for every member assigned to a changed role."""
    user_ids = role.memberships.values_list("user_id", flat=True).distinct()
    for user_id in user_ids:
        invalidate_business_permissions(user_id, role.business_id)


def get_business_permissions(user, business):
    if not user or not user.is_authenticated or not user.is_active or not business:
        return frozenset()
    cache_key = f"biz-permissions:{business.id}:{user.id}"
    permissions = cache.get(cache_key)
    if permissions is None:
        membership = (
            BusinessMembership.objects.filter(
                user=user,
                business=business,
                status=BusinessMembership.Status.ACTIVE,
            )
            .select_related("role")
            .prefetch_related("role__permissions")
            .first()
        )
        permissions = (
            {
                permission.code
                for permission in membership.role.permissions.all()
                if not permission.is_platform_permission
            }
            if membership and membership.role
            else set()
        )
        cache.set(cache_key, permissions, timeout=60)
    return frozenset(permissions)


def has_business_permission(user, business, permission_code):
    return permission_code in get_business_permissions(user, business)


def has_platform_permission(user, permission_code):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.is_superuser:
        return True
    return user.platform_roles.filter(permissions__code=permission_code).exists()


def get_user_access_payload(user):
    """Resolve portal access without exposing internal role names or user types."""
    from apps.authorization.models import PlatformRole

    has_platform_access = (
        user.is_superuser
        or PlatformRole.objects.filter(
            users=user,
            permissions__is_platform_permission=True,
        ).exists()
    )

    memberships = (
        BusinessMembership.objects.filter(
            user=user,
            status=BusinessMembership.Status.ACTIVE,
        )
        .select_related("business", "role")
        .prefetch_related("role__permissions")
        .order_by("created_at")
    )

    businesses = []
    for membership in memberships:
        if membership.role is None:
            continue
        capabilities = sorted(
            {
                permission.code
                for permission in membership.role.permissions.all()
                if not permission.is_platform_permission
            }
        )
        if not capabilities:
            continue
        businesses.append(
            {
                "id": str(membership.business_id),
                "name": membership.business.name,
                "slug": membership.business.slug,
                "membership_status": membership.status,
                "approval_status": membership.business.approval_status,
                "publication_status": membership.business.publication_status,
                "capabilities": capabilities,
            }
        )

    if has_platform_access:
        destination = "/platform/"
    elif len(businesses) == 1:
        destination = f"/businesses/{businesses[0]['id']}/manage/"
    elif len(businesses) > 1:
        destination = "/workspace/"
    else:
        destination = "/account/profile/"

    platform_capabilities = sorted(
        set(
            Permission.objects.filter(
                platform_roles__users=user,
                is_platform_permission=True,
            ).values_list("code", flat=True)
        )
    )

    return {
        "businesses": businesses,
        "platform_capabilities": platform_capabilities,
        "destination": destination,
    }
