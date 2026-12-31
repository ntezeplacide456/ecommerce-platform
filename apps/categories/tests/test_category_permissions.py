import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.authorization.models import Permission, Role
from apps.businesses.services import register_business
from apps.categories.models import Category
from apps.memberships.models import BusinessMembership


@pytest.mark.django_db
def test_category_tree_uses_canonical_category_view_permission():
    from django.core.management import call_command

    call_command("seed_permissions")
    owner = User.objects.create_user(
        email="category-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=owner,
        data={
            "name": "Category Permission Shop",
            "contact_email": "category-shop@example.com",
            "country": "RW",
            "city": "Kigali",
        },
    )
    parent = Category.objects.create(
        name="Electronics",
        slug="electronics",
    )
    Category.objects.create(
        parent=parent,
        name="Phones",
        slug="phones",
    )

    client = APIClient()
    client.force_authenticate(owner)
    response = client.get(f"/api/v1/businesses/{business.id}/categories/tree/")

    assert response.status_code == 200
    assert response.data[0]["name"] == "Electronics"
    assert response.data[0]["children"][0]["name"] == "Phones"

    second_business = register_business(
        user=owner,
        data={
            "name": "Second Category Shop",
            "contact_email": "second-category-shop@example.com",
            "country": "RW",
            "city": "Kigali",
        },
    )
    second_response = client.get(
        f"/api/v1/businesses/{second_business.id}/categories/tree/"
    )
    assert second_response.status_code == 200
    assert second_response.data[0]["name"] == "Electronics"


@pytest.mark.django_db
def test_category_manager_can_read_tree_with_category_view_permission():
    from django.core.management import call_command

    call_command("seed_permissions")
    owner = User.objects.create_user(
        email="category-role-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=owner,
        data={
            "name": "Category Role Shop",
            "contact_email": "category-role-shop@example.com",
            "country": "RW",
            "city": "Kigali",
        },
    )
    viewer = User.objects.create_user(
        email="category-viewer@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    role = Role.objects.create(business=business, name="Category Viewer")
    role.permissions.set(Permission.objects.filter(code="category.view"))
    BusinessMembership.objects.create(
        business=business,
        user=viewer,
        role=role,
        status=BusinessMembership.Status.ACTIVE,
    )

    client = APIClient()
    client.force_authenticate(viewer)
    response = client.get(f"/api/v1/businesses/{business.id}/categories/tree/")

    assert response.status_code == 200
