import pytest
from django.core.management import call_command

from apps.accounts.models import User
from apps.authorization.models import PlatformRole


@pytest.mark.django_db
def test_grant_platform_admin_assigns_real_platform_permissions():
    user = User.objects.create_user(
        email="new-platform-admin@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )

    call_command("grant_platform_admin", user.email)

    role = PlatformRole.objects.get(name=PlatformRole.Name.PLATFORM_ADMINISTRATOR)
    assert role.users.filter(pk=user.pk).exists()
    assert role.permissions.filter(code="platform.business.approve").exists()
    assert role.permissions.filter(code="platform.metrics.view").exists()


@pytest.mark.django_db
def test_permission_save_preserves_dotted_permission_code():
    from apps.authorization.models import Permission

    permission = Permission.objects.create(
        code="test.permission.view",
        name="View business",
        is_platform_permission=False,
    )

    assert permission.code == "test.permission.view"


@pytest.mark.django_db
def test_permission_seed_repairs_legacy_undotted_role_grants():
    from django.core.management import call_command

    from apps.authorization.models import Permission, Role
    from apps.businesses.services import register_business

    call_command("seed_permissions")
    user = User.objects.create_user(
        email="legacy-permissions@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Legacy Permission Shop",
            "contact_email": "legacy@example.com",
            "country": "Rwanda",
            "city": "Kigali",
        },
    )
    owner_role = Role.objects.get(business=business, name="BUSINESS_OWNER")
    legacy = Permission.objects.create(
        code="businessview",
        name="Legacy business view",
        is_platform_permission=False,
    )
    owner_role.permissions.add(legacy)

    call_command("seed_permissions")

    owner_role.refresh_from_db()
    assert owner_role.permissions.filter(code="business.view").exists()
    assert not Permission.objects.filter(pk=legacy.pk).exists()
