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
        code="business.view",
        name="View business",
        is_platform_permission=False,
    )

    assert permission.code == "business.view"
