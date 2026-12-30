from apps.authorization.catalog import BUSINESS_PERMISSIONS
from apps.authorization.models import Permission, Role

DEFAULT_ROLE_PERMISSIONS = {
    "BUSINESS_OWNER": set(BUSINESS_PERMISSIONS),
    "BUSINESS_ADMIN": {
        "business.view",
        "business.update",
        "business.publish",
        "business.unpublish",
        "business.manage_members",
        "business.manage_roles",
        "business.view_audit",
        "member.invite",
        "member.view",
        "member.update",
        "member.remove",
        "role.create",
        "role.view",
        "role.update",
        "role.delete",
        "role.assign",
    },
    "PRODUCT_MANAGER": {
        "product.create",
        "product.view",
        "product.update",
        "product.publish",
        "product.unpublish",
        "category.create",
        "category.view",
        "category.update",
        "attribute.create",
        "attribute.view",
        "attribute.update",
        "variant.create",
        "variant.view",
        "variant.update",
        "media.upload",
        "media.view",
    },
    "INVENTORY_MANAGER": {
        "inventory.view",
        "inventory.update",
        "inventory.adjust",
        "product.view",
        "variant.view",
    },
    "ORDER_MANAGER": {"order.view", "order.update", "order.fulfill"},
    "SALES_EMPLOYEE": {"order.view", "order.update", "product.view"},
    "CUSTOMER_SUPPORT": {"order.view", "member.view", "product.view"},
}


def ensure_business_roles(business):
    permissions = {
        permission.code: permission
        for permission in Permission.objects.filter(is_platform_permission=False)
    }
    created = {}
    for name, permission_codes in DEFAULT_ROLE_PERMISSIONS.items():
        role, _ = Role.objects.get_or_create(
            business=business,
            name=name,
            defaults={
                "description": f"Default {name.lower().replace('_', ' ')} role",
                "is_system": True,
            },
        )
        role.permissions.set(
            [permissions[code] for code in permission_codes if code in permissions]
        )
        created[name] = role
    return created
