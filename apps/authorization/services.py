# from django.core.cache import cache

# from apps.memberships.models import BusinessMembership



# def invalidate_business_permissions(user_id, business_id):
#     cache.delete(f"biz-permissions:{business_id}:{user_id}")


# def has_business_permission(user, business, permission_code):
#     if not user or not user.is_authenticated or not user.is_active:
#         return False
#     if not business:
#         return False
#     cache_key = f"biz-permissions:{business.id}:{user.id}"
#     permissions = cache.get(cache_key)
#     if permissions is None:
#         membership = (
#             BusinessMembership.objects.filter(
#                 user=user,
#                 business=business,
#                 status=BusinessMembership.Status.ACTIVE,
#             )
#             .select_related("role")
#             .prefetch_related("role__permissions")
#             .first()
#         )
#         if membership is None:
#             permissions = set()
#         else:
#             permissions = set(membership.role.permissions.values_list("code", flat=True))
#         cache.set(cache_key, permissions, timeout=60)
#     return permission_code in permissions


# def has_platform_permission(user, permission_code):
#     if not user or not user.is_authenticated or not user.is_active:
#         return False
#     return user.platform_roles.filter(permissions__code=permission_code).exists()
# def get_user_access_payload(user):
#     """Compute the role/access payload for a user.

#     Returns:
#         {
#             "is_platform_admin": bool,
#             "platform_permissions": [code, ...],
#             "businesses": [
#                 {
#                     "id": str(business.id),
#                     "name": business.name,
#                     "slug": business.slug,
#                     "roles": [role.name, ...],
#                     "permissions": sorted(set(codes)),  # union across active roles
#                     "membership_status": "ACTIVE",
#                 },
#                 ...
#             ],
#         }
#     """
#     from apps.authorization.models import PlatformRole

#     # Platform scope: derive from PlatformRole assignments (if any)
#     platform_roles = PlatformRole.objects.filter(users=user).prefetch_related("permissions")
#     platform_permission_codes = set()
#     for role in platform_roles:
#         platform_permission_codes.update(role.permissions.values_list("code", flat=True))

#     # Business scope: active memberships only
#     memberships = (
#         BusinessMembership.objects.filter(user=user, status=BusinessMembership.Status.ACTIVE)
#         .select_related("business")
#         .prefetch_related("roles__permissions")
#     )

#     businesses = []
#     for membership in memberships:
#         # Only roles belonging to the current business count
#         business_roles = [r for r in membership.roles.all() if r.business_id == membership.business_id]
#         perm_codes = set()
#         for role in business_roles:
#             perm_codes.update(role.permissions.values_list("code", flat=True))
#         businesses.append(
#             {
#                 "id": str(membership.business_id),
#                 "name": membership.business.name,
#                 "slug": membership.business.slug,
#                 "roles": sorted(r.name for r in business_roles),
#                 "permissions": sorted(perm_codes),
#                 "membership_status": membership.status,
#             }
#         )

#     return {
#         "is_platform_admin": bool(platform_permission_codes),
#         "platform_permissions": sorted(platform_permission_codes),
#         "businesses": businesses,
#     }

from django.core.cache import cache

from apps.memberships.models import BusinessMembership


def invalidate_business_permissions(user_id, business_id):
    cache.delete(f"biz-permissions:{business_id}:{user_id}")


def has_business_permission(user, business, permission_code):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if not business:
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
            permissions = {p.code for p in membership.role.permissions.all()}
        cache.set(cache_key, permissions, timeout=60)
    return permission_code in permissions


def has_platform_permission(user, permission_code):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.platform_roles.filter(permissions__code=permission_code).exists()


def get_user_access_payload(user):
    """Compute the role/access payload for a user.

    Returns:
        {
            "is_platform_admin": bool,
            "platform_permissions": [code, ...],
            "businesses": [
                {
                    "id": str(business.id),
                    "name": business.name,
                    "slug": business.slug,
                    "roles": [role.name, ...],
                    "permissions": sorted(set(codes)),  # union across active roles
                    "membership_status": "ACTIVE",
                },
                ...
            ],
        }
    """
    from apps.authorization.models import PlatformRole

    # Platform scope: derive from PlatformRole assignments (if any)
    platform_roles = PlatformRole.objects.filter(users=user).prefetch_related("permissions")
    platform_permission_codes = set()
    for role in platform_roles:
        platform_permission_codes.update(p.code for p in role.permissions.all())

    # Business scope: active memberships only
    memberships = (
        BusinessMembership.objects.filter(user=user, status=BusinessMembership.Status.ACTIVE)
        .select_related("business", "role")
        .prefetch_related("role__permissions")
    )

    businesses = []
    for membership in memberships:
        role = membership.role
        if role is not None and role.business_id == membership.business_id:
            business_roles = [role]
            perm_codes = {p.code for p in role.permissions.all()}
        else:
            business_roles = []
            perm_codes = set()

        businesses.append(
            {
                "id": str(membership.business_id),
                "name": membership.business.name,
                "slug": membership.business.slug,
                "roles": sorted(r.name for r in business_roles),
                "permissions": sorted(perm_codes),
                "membership_status": membership.status,
            }
        )

    return {
        "is_platform_admin": bool(platform_permission_codes),
        "platform_permissions": sorted(platform_permission_codes),
        "businesses": businesses,
    }