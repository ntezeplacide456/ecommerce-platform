import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.businesses.services import register_business


@pytest.mark.django_db
def test_variant_update_replaces_attribute_combination():
    call_command("seed_permissions")
    user = User.objects.create_user(
        email="variant-owner@example.com",
        password="StrongPassword123!",
        email_verified=True,
    )
    business = register_business(
        user=user,
        data={
            "name": "Variant Shop",
            "contact_email": "variant@example.com",
            "country": "US",
            "city": "Seattle",
        },
    )
    client = APIClient()
    client.force_authenticate(user)
    product_response = client.post(
        f"/api/v1/businesses/{business.id}/products/",
        {"name": "Running Shoe", "base_price": "100.00", "product_type": "VARIABLE"},
        format="json",
    )
    assert product_response.status_code == 201
    product_id = product_response.data["id"]
    attribute_response = client.post(
        f"/api/v1/businesses/{business.id}/attributes/",
        {"name": "Size", "data_type": "SELECT", "is_variant_attribute": True},
        format="json",
    )
    assert attribute_response.status_code == 201
    attribute_id = attribute_response.data["id"]
    values_endpoint = f"/api/v1/businesses/{business.id}/attributes/{attribute_id}/values/"
    small = client.post(values_endpoint, {"value": "40", "display_label": "EU 40"}, format="json")
    large = client.post(values_endpoint, {"value": "42", "display_label": "EU 42"}, format="json")
    assert small.status_code == 201
    assert large.status_code == 201
    variants_endpoint = f"/api/v1/businesses/{business.id}/products/{product_id}/variants/"
    created = client.post(
        variants_endpoint,
        {"name": "Running Shoe - EU 40", "attribute_value_ids": [small.data["id"]]},
        format="json",
    )
    assert created.status_code == 201
    updated = client.patch(
        f"{variants_endpoint}{created.data['id']}/",
        {"name": "Running Shoe - EU 42", "attribute_value_ids": [large.data["id"]]},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.data["name"] == "Running Shoe - EU 42"
    assert updated.data["selected_attribute_value_ids"] == [large.data["id"]]