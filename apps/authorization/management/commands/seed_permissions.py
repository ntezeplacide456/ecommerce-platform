from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils.text import slugify

from apps.authorization.catalog import PERMISSION_CATALOG, PLATFORM_PERMISSIONS
from apps.authorization.models import Permission, PlatformRole
from apps.authorization.seed import ensure_business_roles
from apps.businesses.models import Business


class Command(BaseCommand):
    help = "Idempotently seed permissions and repair existing business and platform role grants."

    @transaction.atomic
    def handle(self, *args, **options):
        for code, name in PERMISSION_CATALOG.items():
            Permission.objects.update_or_create(
                code=code,
                defaults={
                    "name": name,
                    "description": name,
                    "is_platform_permission": code in PLATFORM_PERMISSIONS,
                },
            )

        # Earlier permission normalization stripped dots from identifiers.
        # Move existing grants to the canonical dotted code before removing
        # the malformed legacy permission row.
        for code in PERMISSION_CATALOG:
            legacy_code = slugify(code)
            if legacy_code == code:
                continue
            legacy_permissions = Permission.objects.filter(
                Q(code=legacy_code) | Q(code__startswith=f"{legacy_code}.")
            )
            canonical = Permission.objects.get(code=code)
            for legacy in legacy_permissions:
                if not canonical.is_platform_permission:
                    for role in legacy.business_roles.all():
                        role.permissions.add(canonical)
                for role in legacy.platform_roles.all():
                    role.permissions.add(canonical)
                legacy.delete()

        role_permissions = {
            "Platform Owner": set(PLATFORM_PERMISSIONS),
            "Platform Administrator": set(PLATFORM_PERMISSIONS) - {"platform.role.manage"},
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
        for name, codes in role_permissions.items():
            role, _ = PlatformRole.objects.get_or_create(name=name)
            role.permissions.set(Permission.objects.filter(code__in=codes))

        for business in Business.objects.iterator():
            ensure_business_roles(business)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {Permission.objects.count()} permissions, "
                f"{PlatformRole.objects.count()} platform role templates, "
                "and synchronized existing business access profiles."
            )
        )
