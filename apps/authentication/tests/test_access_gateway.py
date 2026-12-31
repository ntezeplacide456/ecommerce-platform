import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.authorization.models import Permission, PlatformRole
from apps.businesses.services import register_business
from django.core.management import call_command


@pytest.mark.django_db
def test_customer_login_resolves_customer_destination_without_role_labels():
    user = User.objects.create_user(
        email="customer-gateway@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )

    response = APIClient().post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "StrongPassword123!"},
        format="json",
    )

    assert response.status_code == 200
    assert response.data["user"]["destination"] == "/account/profile/"
    assert "is_platform_admin" not in response.data["user"]
    assert "platform_permissions" not in response.data["user"]
    assert response.data["user"]["businesses"] == []


@pytest.mark.django_db
def test_business_login_routes_to_business_workspace_without_exposing_role_name():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="business-gateway@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Gateway Store",
            "contact_email": "store@example.com",
            "country": "Rwanda",
            "city": "Kigali",
        },
    )

    response = APIClient().post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "StrongPassword123!"},
        format="json",
    )

    assert response.status_code == 200
    payload = response.data["user"]
    assert payload["destination"] == f"/businesses/{business.id}/manage/"
    assert len(payload["businesses"]) == 1
    assert "roles" not in payload["businesses"][0]
    assert "role" not in payload["businesses"][0]


@pytest.mark.django_db
def test_platform_access_has_priority_over_business_workspace():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="platform-gateway@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    permission = Permission.objects.create(
        code="platform.metrics.view",
        name="View platform metrics",
        is_platform_permission=True,
    )
    platform_role = PlatformRole.objects.create(
        name=PlatformRole.Name.PLATFORM_ADMINISTRATOR,
        description="Test platform access",
    )
    platform_role.permissions.add(permission)
    platform_role.users.add(user)

    response = APIClient().post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "StrongPassword123!"},
        format="json",
    )

    assert response.status_code == 200
    assert response.data["user"]["destination"] == "/platform/"
    assert "is_platform_admin" not in response.data["user"]


@pytest.mark.django_db
def test_business_portal_shell_uses_jwt_api_for_authorization():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="portal-shell@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Portal Shell Store",
            "contact_email": "portal@example.com",
            "country": "Rwanda",
            "city": "Kigali",
        },
    )
    client = APIClient()

    page = client.get(f"/businesses/{business.id}/manage/")
    dashboard = client.get(f"/api/v1/businesses/{business.id}/dashboard/")

    assert page.status_code == 200
    assert dashboard.status_code == 401


@pytest.mark.django_db
def test_django_superuser_is_routed_to_platform_operations():
    user = User.objects.create_superuser(
        email="superuser-gateway@example.com",
        password="StrongPassword123!",
    )

    response = APIClient().post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "StrongPassword123!"},
        format="json",
    )

    assert response.status_code == 200
    assert response.data["user"]["destination"] == "/platform/"


@pytest.mark.django_db
def test_multiple_business_memberships_route_to_workspace_selector():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="multi-business@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    for name, email in [
        ("First Workspace", "first@example.com"),
        ("Second Workspace", "second@example.com"),
    ]:
        register_business(
            user=user,
            data={
                "name": name,
                "contact_email": email,
                "country": "Rwanda",
                "city": "Kigali",
            },
        )

    response = APIClient().post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "StrongPassword123!"},
        format="json",
    )

    assert response.status_code == 200
    assert response.data["user"]["destination"] == "/workspace/"
    assert len(response.data["user"]["businesses"]) == 2
