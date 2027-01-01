import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.businesses.services import register_business
from apps.idempotency.models import IdempotencyRecord
from apps.products.models import Product


@pytest.mark.django_db
def test_verified_owner_can_create_tenant_product():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="catalog-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Catalog Shop",
            "contact_email": "catalog@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    client = APIClient()
    client.force_authenticate(user)
    response = client.post(
        f"/api/v1/businesses/{business.id}/products/",
        {
            "name": "Test Product",
            "sku": "TEST-001",
            "base_price": "100.00",
            "currency": "RWF",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="catalog-create-001",
    )
    assert response.status_code == 201
    product = Product.objects.get(pk=response.data["id"], business=business)
    assert product.sku.startswith("SKU-")
    assert product.sku != "TEST-001"


@pytest.mark.django_db
def test_duplicate_sku_is_rejected():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="sku-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "SKU Shop",
            "contact_email": "sku@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    client = APIClient()
    client.force_authenticate(user)
    payload = {"name": "SKU Product", "sku": "DUP-001", "base_price": "50.00"}
    first = client.post(
        f"/api/v1/businesses/{business.id}/products/",
        payload,
        format="json",
    )
    second = client.post(
        f"/api/v1/businesses/{business.id}/products/",
        payload,
        format="json",
    )
    assert first.status_code == 201
    assert second.status_code == 201
    first_product = Product.objects.get(pk=first.data["id"], business=business)
    second_product = Product.objects.get(pk=second.data["id"], business=business)
    assert first_product.sku.startswith("SKU-")
    assert second_product.sku.startswith("SKU-")
    assert first_product.sku != second_product.sku


@pytest.mark.django_db
def test_idempotency_replays_same_payload():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="idem-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Idempotent Shop",
            "contact_email": "idem@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    client = APIClient()
    client.force_authenticate(user)
    payload = {"name": "Replay Product", "sku": "IDEM-001", "base_price": "25.00"}
    first = client.post(
        f"/api/v1/businesses/{business.id}/products/",
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="replay-001",
    )
    second = client.post(
        f"/api/v1/businesses/{business.id}/products/",
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="replay-001",
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.data["id"] == second.data["id"]
    assert IdempotencyRecord.objects.filter(key="replay-001").count() == 1


@pytest.mark.django_db
def test_cross_business_product_is_hidden():
    call_command("seed_permissions")
    owner_a = User.objects.create_user(
        email="phase2-a@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    owner_b = User.objects.create_user(
        email="phase2-b@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business_a = register_business(
        user=owner_a,
        data={
            "name": "Business A",
            "contact_email": "a@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    register_business(
        user=owner_b,
        data={
            "name": "Business B",
            "contact_email": "b@example.com",
            "country": "US",
            "city": "Portland",
        },
    )
    product = Product.objects.create(
        business=business_a,
        name="Hidden Product",
        slug="hidden-product",
        base_price="10.00",
        created_by=owner_a,
        updated_by=owner_a,
    )
    client = APIClient()
    client.force_authenticate(owner_b)
    response = client.get(f"/api/v1/businesses/{business_a.id}/products/{product.id}/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_product_seo_slug_can_be_created_and_updated():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="seo-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "SEO Shop",
            "contact_email": "seo@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    client = APIClient()
    client.force_authenticate(user)
    endpoint = f"/api/v1/businesses/{business.id}/products/"
    created = client.post(
        endpoint,
        {"name": "Timber Shoes", "slug": "timber-running-shoes", "base_price": "75.00"},
        format="json",
    )
    assert created.status_code == 201
    assert created.data["slug"] == "timber-running-shoes"
    updated = client.patch(
        f"{endpoint}{created.data['id']}/",
        {"slug": "timber-trail-shoes"},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.data["slug"] == "timber-trail-shoes"