from django.core.cache import cache

from apps.memberships.models import BusinessMembership


def invalidate_business_permissions(user_id, business_id):
    cache.delete(f"biz-permissions:{business_id}:{user_id}")


def invalidate_business_role_permissions(role):
    """Invalidate cached access for every member assigned to a changed role."""
    user_ids = role.memberships.values_list("user_id", flat=True).distinct()
    for user_id in user_ids:
        invalidate_business_permissions(user_id, role.business_id)


def has_business_permission(user, business, permission_code):
    if not user or not user.is_authenticated or not user.is_active or not business:
        return False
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
        if membership is None or membership.role is None:
            permissions = set()
        else:
            permissions = {
                permission.code
                for permission in membership.role.permissions.all()
                if not permission.is_platform_permission
            }
        cache.set(cache_key, permissions, timeout=60)
    return permission_code in permissions


def has_platform_permission(user, permission_code):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.platform_roles.filter(permissions__code=permission_code).exists()


def get_user_access_payload(user):
    """Return platform permissions and each active business membership's access."""
    from apps.authorization.models import PlatformRole

    platform_roles = PlatformRole.objects.filter(users=user).prefetch_related("permissions")
    platform_permission_codes = {
        permission.code
        for role in platform_roles
        for permission in role.permissions.all()
    }

    memberships = (
        BusinessMembership.objects.filter(user=user, status=BusinessMembership.Status.ACTIVE)
        .select_related("business", "role")
        .prefetch_related("role__permissions")
    )
    businesses = []
    for membership in memberships:
        role = membership.role
        valid_role = role is not None and role.business_id == membership.business_id
        permissions = (
            [
                permission
                for permission in role.permissions.all()
                if not permission.is_platform_permission
            ]
            if valid_role
            else []
        )
        businesses.append(
            {
                "id": str(membership.business_id),
                "name": membership.business.name,
                "slug": membership.business.slug,
                "roles": [role.name] if valid_role else [],
                "permissions": sorted({permission.code for permission in permissions}),
                "membership_status": membership.status,
            }
        )
    return {
        "is_platform_admin": bool(platform_permission_codes),
        "platform_permissions": sorted(platform_permission_codes),
        "businesses": businesses,
    }
