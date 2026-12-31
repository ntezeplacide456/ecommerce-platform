import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.authorization.models import Role
from apps.authorization.services import has_business_permission
from apps.businesses.services import register_business
from apps.memberships.models import BusinessMembership


def create_owner_and_business():
    from django.core.management import call_command

    call_command("seed_permissions")
    owner = User.objects.create_user(
        email="role-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=owner,
        data={
            "name": "Role Test Shop",
            "contact_email": "shop@example.com",
            "country": "RW",
            "city": "Kigali",
        },
    )
    return owner, business


@pytest.mark.django_db
def test_permission_catalog_excludes_platform_permissions():
    owner, business = create_owner_and_business()
    client = APIClient()
    client.force_authenticate(owner)

    response = client.get(f"/api/v1/businesses/{business.id}/permissions/")

    assert response.status_code == 200
    codes = {item["code"] for item in response.data}
    assert "product.create" in codes
    assert "platform.business.approve" not in codes


@pytest.mark.django_db
def test_business_role_cannot_receive_platform_permission():
    owner, business = create_owner_and_business()
    role = Role.objects.create(business=business, name="Custom Staff")
    client = APIClient()
    client.force_authenticate(owner)

    response = client.post(
        f"/api/v1/businesses/{business.id}/roles/{role.id}/permissions/",
        {"permission_codes": ["platform.business.approve"]},
        format="json",
    )

    assert response.status_code == 400
    assert not role.permissions.filter(code="platform.business.approve").exists()


@pytest.mark.django_db
def test_role_permission_update_invalidates_all_assigned_members():
    owner, business = create_owner_and_business()
    member = User.objects.create_user(
        email="role-member@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    role = Role.objects.create(business=business, name="Catalog Editor")
    BusinessMembership.objects.create(
        business=business,
        user=member,
        role=role,
        status=BusinessMembership.Status.ACTIVE,
    )

    assert not has_business_permission(member, business, "product.create")

    client = APIClient()
    client.force_authenticate(owner)
    response = client.post(
        f"/api/v1/businesses/{business.id}/roles/{role.id}/permissions/",
        {"permission_codes": ["product.create"]},
        format="json",
    )

    assert response.status_code == 200
    assert has_business_permission(member, business, "product.create")
