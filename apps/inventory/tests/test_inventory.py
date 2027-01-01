import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.businesses.services import register_business
from apps.inventory.models import InventoryItem
from apps.products.models import Product


@pytest.mark.django_db
def test_concurrent_style_inventory_adjustment_is_safe():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="inventory-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Inventory Shop",
            "contact_email": "inventory@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    product = Product.objects.create(
        business=business,
        name="Inventory Product",
        slug="inventory-product",
        base_price="20.00",
        created_by=user,
        updated_by=user,
    )
    item = InventoryItem.objects.create(
        business=business,
        product=product,
        quantity_on_hand=5,
    )
    client = APIClient()
    client.force_authenticate(user)
    response = client.post(
        f"/api/v1/businesses/{business.id}/inventory/adjust/",
        {
            "inventory_item_id": str(item.id),
            "quantity_delta": 5,
            "reason": "Stock received",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="inventory-adjust-001",
    )
    assert response.status_code == 200
    item.refresh_from_db()
    assert item.quantity_on_hand == 10

    listing = client.get(f"/api/v1/businesses/{business.id}/inventory/")
    assert listing.status_code == 200
    assert listing.data[0]["product_id"] == str(product.id)
    assert listing.data[0]["quantity_on_hand"] == 10
