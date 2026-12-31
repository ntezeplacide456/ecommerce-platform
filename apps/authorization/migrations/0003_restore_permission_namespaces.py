from django.db import migrations


PLATFORM_CODES = {
    "platform.business.view_pending",
    "platform.business.review",
    "platform.business.approve",
    "platform.business.reject",
    "platform.business.suspend",
    "platform.business.reinstate",
    "platform.user.view_limited",
    "platform.user.suspend",
    "platform.role.view",
    "platform.role.manage",
    "platform.audit.view",
    "platform.metrics.view",
}

BUSINESS_CODES = {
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
    "product.create",
    "product.view",
    "product.update",
    "product.delete",
    "product.bulk_create",
    "product.bulk_update",
    "product.publish",
    "product.unpublish",
    "category.create",
    "category.update",
    "category.delete",
    "inventory.view",
    "inventory.update",
    "order.view",
    "order.update",
    "order.fulfill",
    "payment.manage",
    "payment.verify",
    "promotion.create",
    "promotion.update",
    "promotion.activate",
    "promotion.deactivate",
    "category.view",
    "attribute.create",
    "attribute.view",
    "attribute.update",
    "attribute.delete",
    "variant.create",
    "variant.view",
    "variant.update",
    "variant.delete",
    "media.upload",
    "media.view",
    "media.delete",
    "inventory.adjust",
}

DEFAULT_BUSINESS_ROLE_PERMISSIONS = {
    "BUSINESS_OWNER": BUSINESS_CODES,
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

DEFAULT_PLATFORM_ROLE_PERMISSIONS = {
    "Platform Owner": PLATFORM_CODES,
    "Platform Administrator": PLATFORM_CODES - {"platform.role.manage"},
    "Business Verification Officer": {
        "platform.business.view_pending",
        "platform.business.review",
        "platform.business.approve",
        "platform.business.reject",
    },
    "Platform Support Agent": {
        "platform.business.view_pending",
        "platform.user.view_limited",
        "platform.audit.view",
    },
    "Registered User": set(),
}


def restore_permission_namespaces(apps, schema_editor):
    Permission = apps.get_model("authorization", "Permission")
    BusinessRole = apps.get_model("authorization", "Role")
    PlatformRole = apps.get_model("authorization", "PlatformRole")

    all_codes = PLATFORM_CODES | BUSINESS_CODES
    for code in sorted(all_codes):
        legacy_code = code.replace(".", "")
        canonical = Permission.objects.filter(code=code).first()
        legacy = Permission.objects.filter(code=legacy_code).first()

        if canonical is None and legacy is not None:
            Permission.objects.filter(pk=legacy.pk).update(code=code)
            canonical = legacy
        elif canonical is not None and legacy is not None and legacy.pk != canonical.pk:
            for role in legacy.business_roles.all():
                role.permissions.add(canonical)
            for role in legacy.platform_roles.all():
                role.permissions.add(canonical)
            legacy.delete()

        if canonical is None:
            canonical = Permission.objects.create(
                code=code,
                name=code.replace(".", " ").replace("_", " ").title(),
                description=code.replace(".", " ").replace("_", " ").title(),
                is_platform_permission=code in PLATFORM_CODES,
            )

        if canonical.is_platform_permission != (code in PLATFORM_CODES):
            Permission.objects.filter(pk=canonical.pk).update(
                is_platform_permission=code in PLATFORM_CODES
            )

    for role in BusinessRole.objects.filter(is_system=True):
        permission_codes = DEFAULT_BUSINESS_ROLE_PERMISSIONS.get(role.name)
        if permission_codes is not None:
            role.permissions.set(Permission.objects.filter(code__in=permission_codes))

    for role in PlatformRole.objects.all():
        permission_codes = DEFAULT_PLATFORM_ROLE_PERMISSIONS.get(role.name)
        if permission_codes is not None:
            role.permissions.set(Permission.objects.filter(code__in=permission_codes))


class Migration(migrations.Migration):
    dependencies = [
        ("authorization", "0002_alter_permission_code"),
    ]

    operations = [
        migrations.RunPython(restore_permission_namespaces, migrations.RunPython.noop),
    ]
